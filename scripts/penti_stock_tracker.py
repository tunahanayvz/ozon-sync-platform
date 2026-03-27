"""
Penti Stock Tracker
Checks stock status of all uploaded products daily.
- If all sizes out of stock -> archive on Ozon
- If back in stock -> unarchive on Ozon

Location: scripts/penti_stock_tracker.py
Usage:
    python3 scripts/penti_stock_tracker.py           # check all
    python3 scripts/penti_stock_tracker.py --dry-run # check only, no Ozon update
"""

import asyncio
import json
import logging
import argparse
import requests
import os
from pathlib import Path
from datetime import datetime, timezone
from dotenv import load_dotenv
from playwright.async_api import async_playwright

load_dotenv(Path(__file__).parent.parent / ".env")

PROJECT_ROOT  = Path(__file__).resolve().parent.parent
DATA_DIR      = PROJECT_ROOT / "data" / "penti"
STOCK_FILE    = DATA_DIR / "stock_status.json"
STOCK_LOG     = DATA_DIR / "stock_changes.json"
LOG_DIR       = PROJECT_ROOT / "logs"

LOG_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_DIR / "penti_stock.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
log = logging.getLogger("stock")

OZON_HEADERS = {
    "Client-Id":    os.getenv("OZON_CLIENT_ID"),
    "Api-Key":      os.getenv("OZON_API_KEY"),
    "Content-Type": "application/json",
}
OZON_BASE = "https://api-seller.ozon.ru"

CONCURRENCY = 8
TIMEOUT_MS  = 20_000


# ─────────────────────────────────────────────
# Load all uploaded products
# ─────────────────────────────────────────────
def load_uploaded_products() -> list[dict]:
    """Load all products from translated upload files."""
    translated_dir = DATA_DIR / "translated"
    products = []
    for f in sorted(translated_dir.glob("*.json")):
        for p in json.loads(f.read_text(encoding="utf-8")):
            if p.get("product_code") and p.get("url"):
                products.append({
                    "product_code": p["product_code"],
                    "url":          p["url"],
                })
    return products


# ─────────────────────────────────────────────
# Load/save stock status
# ─────────────────────────────────────────────
def load_stock() -> dict:
    if STOCK_FILE.exists():
        return json.loads(STOCK_FILE.read_text(encoding="utf-8"))
    return {}


def save_stock(stock: dict):
    STOCK_FILE.write_text(
        json.dumps(stock, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )


def load_stock_log() -> list:
    if STOCK_LOG.exists():
        return json.loads(STOCK_LOG.read_text(encoding="utf-8"))
    return []


def save_stock_log(log_entries: list):
    STOCK_LOG.write_text(
        json.dumps(log_entries, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )


# ─────────────────────────────────────────────
# Scrape stock from Penti product page
# ─────────────────────────────────────────────
async def scrape_stock(page, url: str) -> dict:
    """Returns {size: in_stock} dict for a product URL."""
    try:
        await page.goto(url, wait_until="domcontentloaded", timeout=TIMEOUT_MS)
        await page.wait_for_timeout(2000)

        variants = await page.evaluate(
            "() => {"
            "  const results = {};"
            "  document.querySelectorAll('span.size-title').forEach(span => {"
            "    const size = span.innerText.trim();"
            "    if (!size) return;"
            "    const li = span.closest('li') || span.closest('button')?.parentElement;"
            "    const disabled = li ? (li.classList.contains('disabled') || li.classList.contains('out-of-stock') || li.getAttribute('disabled') !== null) : false;"
            "    const btn = span.closest('button');"
            "    const btnDisabled = btn ? btn.disabled : false;"
            "    results[size] = !(disabled || btnDisabled);"
            "  });"
            "  return results;"
            "}"
        )
        return variants
    except Exception as e:
        log.warning(f"  Failed to scrape {url}: {e}")
        return {}


# ─────────────────────────────────────────────
# Ozon API helpers
# ─────────────────────────────────────────────
def get_ozon_product_id(offer_id: str) -> int | None:
    """Get Ozon product_id by offer_id."""
    r = requests.post(
        f"{OZON_BASE}/v3/product/list",
        headers=OZON_HEADERS,
        json={"filter": {"offer_id": [offer_id]}, "limit": 1},
    )
    items = r.json().get("result", {}).get("items", [])
    return items[0]["product_id"] if items else None


def archive_product(product_id: int):
    r = requests.post(
        f"{OZON_BASE}/v1/product/archive",
        headers=OZON_HEADERS,
        json={"product_id": [product_id]},
    )
    return r.json()


def unarchive_product(product_id: int):
    r = requests.post(
        f"{OZON_BASE}/v1/product/unarchive",
        headers=OZON_HEADERS,
        json={"product_id": [product_id]},
    )
    return r.json()


# ─────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────
async def main(dry_run: bool = False):
    products  = load_uploaded_products()
    old_stock = load_stock()
    stock_log = load_stock_log()
    new_stock  = {}

    log.info(f"Checking stock for {len(products)} products...")

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0.0.0 Safari/537.36"
        )

        sem = asyncio.Semaphore(CONCURRENCY)

        async def check_product(p: dict):
            async with sem:
                page = await context.new_page()
                try:
                    code    = p["product_code"]
                    url     = p["url"]
                    stock   = await scrape_stock(page, url)
                    new_stock[code] = stock

                    if not stock:
                        return

                    in_stock_now  = any(v for v in stock.values())
                    was_in_stock  = any(v for v in old_stock.get(code, {}).values()) if code in old_stock else True

                    if was_in_stock and not in_stock_now:
                        # Went out of stock
                        log.info(f"  OUT OF STOCK: {code}")
                        entry = {
                            "product_code": code,
                            "change": "out_of_stock",
                            "timestamp": datetime.now(timezone.utc).isoformat(),
                        }
                        stock_log.append(entry)

                        if not dry_run:
                            product_id = get_ozon_product_id(code)
                            if product_id:
                                result = archive_product(product_id)
                                log.info(f"  Archived on Ozon: {product_id} -> {result}")
                            else:
                                log.warning(f"  Product not found on Ozon: {code}")

                    elif not was_in_stock and in_stock_now:
                        # Back in stock
                        log.info(f"  BACK IN STOCK: {code}")
                        entry = {
                            "product_code": code,
                            "change": "back_in_stock",
                            "timestamp": datetime.now(timezone.utc).isoformat(),
                        }
                        stock_log.append(entry)

                        if not dry_run:
                            product_id = get_ozon_product_id(code)
                            if product_id:
                                result = unarchive_product(product_id)
                                log.info(f"  Unarchived on Ozon: {product_id} -> {result}")
                            else:
                                log.warning(f"  Product not found on Ozon: {code}")

                finally:
                    await page.close()

        tasks = [check_product(p) for p in products]
        await asyncio.gather(*tasks)
        await browser.close()

    save_stock(new_stock)
    save_stock_log(stock_log)

    total     = len(new_stock)
    in_stock  = sum(1 for s in new_stock.values() if any(v for v in s.values()))
    out_stock = total - in_stock

    log.info(f"\nDone -- {total} products checked")
    log.info(f"  In stock:     {in_stock}")
    log.info(f"  Out of stock: {out_stock}")
    if dry_run:
        log.info("  DRY RUN -- no Ozon updates made")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="Check only, no Ozon updates")
    args = ap.parse_args()
    asyncio.run(main(dry_run=args.dry_run))
