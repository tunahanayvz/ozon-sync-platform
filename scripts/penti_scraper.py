"""
Penti.com Scraper
Project: ~/Projects/ikea-ozon-saas/
Location: scripts/penti_scraper.py
Output: data/penti/penti_{category}_{timestamp}.json

Platform: SAP Hybris / Commerce Cloud
Python: 3.11+

Usage:
    python3 scripts/penti_scraper.py --category sutyen --limit 20   # test
    python3 scripts/penti_scraper.py --category sutyen              # single category
    python3 scripts/penti_scraper.py                                # all categories
    python3 scripts/penti_scraper.py --discovery                    # build category path list
"""

import asyncio
import json
import re
import time
import argparse
import logging
import aiohttp
from pathlib import Path
from datetime import datetime, timezone
from typing import Optional

from playwright.async_api import async_playwright, BrowserContext

# ─────────────────────────────────────────────
# Paths
# ─────────────────────────────────────────────
PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR   = PROJECT_ROOT / "data" / "penti"
LOG_DIR      = PROJECT_ROOT / "logs"

# ─────────────────────────────────────────────
# Config
# ─────────────────────────────────────────────
BASE_URL     = "https://www.penti.com/tr"
CONCURRENCY  = 5
DELAY_MS     = 800
TIMEOUT_MS   = 30_000

# Load categories from penti_scrape_categories.json if available, else use fallback list
_CATEGORIES_FILE = PROJECT_ROOT / "data" / "penti" / "penti_scrape_categories.json"

def load_categories() -> list[str]:
    if _CATEGORIES_FILE.exists():
        data = json.loads(_CATEGORIES_FILE.read_text(encoding="utf-8"))
        slugs = [c["slug"] for c in data if c.get("slug")]
        return slugs
    # Fallback hardcoded list (subset)
    return [
        "bustiyer", "babydoll-bodysuit", "korse", "kombinezon-jupon",
        "balensiz-sutyen", "balenli-sutyen", "dikissiz-sutyen",
        "kulot", "pijama-takimi", "elbise-gecelik", "sabahlik-hirka",
        "kulotlu-corap", "soket-corap-kadin", "bikini", "kadin-mayo",
        "erkek-ic-giyim", "erkek-corap", "erkek-pijama-takimi",
    ]

CATEGORIES = load_categories()

# ─────────────────────────────────────────────
# Logging
# ─────────────────────────────────────────────
LOG_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_DIR / "penti_scraper.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
log = logging.getLogger("penti")


# ─────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────
def parse_price(raw: str) -> Optional[float]:
    """'1.299,99 TL' -> 1299.99"""
    if not raw:
        return None
    cleaned = re.sub(r"[^\d,]", "", raw.strip())
    cleaned = cleaned.replace(",", ".")
    try:
        return float(cleaned)
    except ValueError:
        return None


def timestamp() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")


# ─────────────────────────────────────────────
# Step 1 — Category page -> product URL list
# ─────────────────────────────────────────────
async def scrape_category(context: BrowserContext, slug: str, limit: int = 0) -> list[str]:
    page = await context.new_page()
    urls: list[str] = []
    page_num = 0

    try:
        while True:
            cat_url = f"{BASE_URL}/c/{slug}?currentPage={page_num}"
            log.info(f"  [{slug}] page {page_num + 1} -- {cat_url}")

            await page.goto(cat_url, wait_until="domcontentloaded", timeout=TIMEOUT_MS)
            await page.wait_for_timeout(3000)

            total_links = await page.eval_on_selector_all("a", "els => els.length")
            log.info(f"  [{slug}] total <a> tags on page: {total_links}")

            new_urls = await page.evaluate(
                "() => {"
                "  const all = [...document.querySelectorAll('a[href]')];"
                "  const product = all.map(a => a.href)"
                "    .filter(h => h.includes('/p/') && !h.includes('/c/'));"
                "  return [...new Set(product)];"
                "}"
            )
            new_urls = [u for u in new_urls if u not in urls]
            log.info(f"  [{slug}] product URLs found: {len(new_urls)}")

            if not new_urls:
                log.info(f"  [{slug}] page {page_num + 1}: no products, category done.")
                break

            urls.extend(new_urls)
            log.info(f"  [{slug}] +{len(new_urls)} URLs (total: {len(urls)})")

            if limit and len(urls) >= limit:
                urls = urls[:limit]
                break

            next_btn = await page.query_selector(
                "a.pagination__next, "
                "a[aria-label='Next'], "
                "button[aria-label='Next page'], "
                "li.pagination-next:not(.disabled) a"
            )
            if not next_btn:
                break

            page_num += 1
            await asyncio.sleep(DELAY_MS / 1000)

    finally:
        try:
            html = await page.content()
            debug_path = OUTPUT_DIR / f"debug_{slug}_p{page_num}.html"
            debug_path.write_text(html, encoding="utf-8")
            log.info(f"  Debug HTML -> {debug_path}")
        except Exception:
            pass
        await page.close()

    return urls


# ─────────────────────────────────────────────
# Step 2 — Product detail page
# ─────────────────────────────────────────────
async def scrape_product(context: BrowserContext, url: str) -> Optional[dict]:
    page = await context.new_page()
    try:
        await page.goto(url, wait_until="domcontentloaded", timeout=TIMEOUT_MS)

        try:
            await page.wait_for_selector("span.prc, h1", timeout=15_000)
        except Exception:
            log.warning(f"  Page load failed: {url}")
            return None

        # JSON-LD (most reliable source)
        ld = await page.evaluate("""() => {
            for (const s of document.querySelectorAll('script[type="application/ld+json"]')) {
                try {
                    const d = JSON.parse(s.textContent);
                    if (d['@type'] === 'Product') return d;
                } catch(e) {}
            }
            return null;
        }""")

        # Prices
        prices = await page.evaluate("""() => {
            const first = document.querySelector('span.prc.prc-first');
            const last  = document.querySelector('span.prc.prc-last');
            return {
                normal: first ? first.innerText.trim() : '',
                sale:   last  ? last.innerText.trim()  : '',
            };
        }""")

        normal_price = parse_price(prices["normal"])
        sale_price   = parse_price(prices["sale"])

        # When no discount: only prc-last exists, treat it as normal price
        if not normal_price and sale_price:
            normal_price = sale_price
        elif normal_price and sale_price and sale_price > normal_price:
            normal_price, sale_price = sale_price, normal_price

        discount_pct = (
            round((1 - sale_price / normal_price) * 100, 1)
            if normal_price and sale_price and normal_price > sale_price
            else None
        )

        # Name
        name = (ld or {}).get("name", "")
        if not name:
            el = await page.query_selector("h1")
            name = (await el.inner_text()).strip() if el else ""

        # Product code
        product_code = (ld or {}).get("sku", "")
        if not product_code:
            m = re.search(r"/p/([^/?#]+)$", url)
            product_code = m.group(1) if m else ""

        # Breadcrumb
        crumbs = await page.eval_on_selector_all(
            "nav[aria-label*='read'] a, ol.breadcrumb a, [class*='breadcrumb'] a",
            "els => els.map(e => e.innerText.trim()).filter(Boolean)"
        )
        category_path = " > ".join(crumbs)

        # Variants (sizes + stock)
        variants = await page.evaluate(
            "() => {"
            "  const results = [];"
            "  document.querySelectorAll('span.size-title').forEach(span => {"
            "    const size = span.innerText.trim();"
            "    if (!size) return;"
            "    const parent = span.closest('li, button');"
            "    const inStock = parent"
            "      ? !parent.classList.contains('out-of-stock') &&"
            "        !parent.classList.contains('disabled') &&"
            "        !parent.hasAttribute('disabled')"
            "      : true;"
            "    results.push({ size: size, in_stock: inStock });"
            "  });"
            "  return results;"
            "}"
        )

        # Color — fallback: first word of product name, only if it's not a number
        color = await page.evaluate(
            "() => {"
            "  const el = document.querySelector('[class*=\"selected-color-name\"], .pdp-color-name, [class*=\"colorName\"]');"
            "  if (el) return el.innerText.trim();"
            "  const swatch = document.querySelector('[class*=\"color-swatch\"] img, [class*=\"colorSwatch\"] img');"
            "  return swatch ? (swatch.getAttribute('alt') || swatch.getAttribute('title') || '') : '';"
            "}"
        )
        if not color and name:
            first_word = name.split()[0]
            if not first_word.isdigit():
                color = first_word

        # Material — click accordion first, then read dd.text-capitalize
        await page.evaluate(
            "() => { document.querySelectorAll("
            "  '[class*=\"accordion\"] button, [data-toggle], [aria-expanded=\"false\"]'"
            ").forEach(btn => { try { btn.click(); } catch(e) {} }); }"
        )
        await page.wait_for_timeout(600)

        material = await page.evaluate(
            "() => {"
            "  const dl = document.querySelector('dl.pht-content, dl.pdp-detail-desc');"
            "  if (!dl) return '';"
            "  const dds = [...dl.querySelectorAll('dd.text-capitalize')];"
            "  return dds.map(d => d.innerText.trim()).filter(t => t.includes('%')).join(' / ');"
            "}"
        )

        # Scroll step by step to trigger lazy loading
        for step in range(1, 6):
            await page.evaluate(f"window.scrollTo(0, document.body.scrollHeight * {step} / 5)")
            await page.wait_for_timeout(400)
        await page.wait_for_timeout(600)

        # Images — filter to this product's code only
        images = await page.evaluate(
            "() => {"
            "  const srcs = new Set();"
            "  document.querySelectorAll('img.js-placeholder, img[src*=\"pentiimages\"]').forEach(img => {"
            "    const src = img.src || img.dataset.src || '';"
            "    if (src && src.startsWith('http') && !src.includes('category_')"
            "        && !src.includes('placeholder-new') && !src.includes('banner')"
            "        && !src.includes('rehberi') && !src.includes('koleksiyon')) {"
            "      srcs.add(src);"
            "    }"
            "  });"
            "  return [...srcs].slice(0, 15);"
            "}"
        )
        ld_image = (ld or {}).get("image", "")
        if ld_image:
            images = [ld_image] + [i for i in images if i != ld_image]
        if product_code:
            own = [i for i in images if product_code in i]
            images = own if own else images

        # Discover extra views via CDN URL pattern (_view2, _view3 ...)
        if product_code:
            cdn_base = f"https://file-penti.mncdn.com/mnresize/720/1080/pentiimages/{product_code}"
            all_suffixes = ["_front", "_view1", "_view2", "_view3", "_view4", "_view5"]
            found_suffixes = {s for s in all_suffixes for img in images if s in img}
            missing = [s for s in all_suffixes if s not in found_suffixes]

            if missing:
                connector = aiohttp.TCPConnector(ssl=False)
                async with aiohttp.ClientSession(connector=connector) as session:
                    for suffix in missing:
                        candidate = f"{cdn_base}{suffix}.jpg"
                        try:
                            async with session.head(
                                candidate,
                                timeout=aiohttp.ClientTimeout(total=3)
                            ) as r:
                                if r.status == 200:
                                    images.append(candidate)
                                    log.info(f"  Extra image: {suffix}")
                        except Exception:
                            pass

        # Deduplicate while preserving order
        seen_imgs: set[str] = set()
        unique_images = []
        for img in images:
            if img not in seen_imgs:
                seen_imgs.add(img)
                unique_images.append(img)
        images = unique_images
        images = unique_images

        # Description
        description = (ld or {}).get("description", "")
        if not description:
            desc_el = await page.query_selector("[class*='description'], [itemprop='description']")
            description = (await desc_el.inner_text()).strip() if desc_el else ""
        description = description[:500]

        return {
            "brand":         "penti",
            "url":           url,
            "product_code":  product_code,
            "name":          name,
            "normal_price":  normal_price,
            "sale_price":    sale_price,
            "discount_pct":  discount_pct,
            "currency":      "TRY",
            "color":         color,
            "material":      material,
            "category_path": category_path,
            "variants":      variants,
            "images":        images,
            "description":   description,
            "scraped_at":    datetime.now(timezone.utc).isoformat(),
        }

    except Exception as e:
        log.error(f"  Error -- {url}: {e}")
        return None
    finally:
        await page.close()


# ─────────────────────────────────────────────
# Step 3 — Concurrent product scraping
# ─────────────────────────────────────────────
async def scrape_products_concurrent(context: BrowserContext, urls: list[str]) -> list[dict]:
    sem = asyncio.Semaphore(CONCURRENCY)
    results = []

    async def fetch(url):
        async with sem:
            await asyncio.sleep(DELAY_MS / 1000)
            data = await scrape_product(context, url)
            if data:
                results.append(data)

    tasks = [asyncio.create_task(fetch(u)) for u in urls]
    total = len(tasks)
    done  = 0
    for coro in asyncio.as_completed(tasks):
        await coro
        done += 1
        if done % 10 == 0 or done == total:
            log.info(f"  Progress: {done}/{total}")

    return results


# ─────────────────────────────────────────────
# Step 4 — Save
# ─────────────────────────────────────────────
def save(products: list[dict], slug: str) -> Path:
    path = OUTPUT_DIR / f"penti_{slug}_{timestamp()}.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(products, f, ensure_ascii=False, indent=2)
    log.info(f"  -> {path}  ({len(products)} products)")
    return path


# ─────────────────────────────────────────────
# Browser context factory
# ─────────────────────────────────────────────
async def make_context(playwright):
    browser = await playwright.chromium.launch(
        headless=True,
        args=["--no-sandbox", "--disable-blink-features=AutomationControlled"],
    )
    return browser, await browser.new_context(
        user_agent=(
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        ),
        locale="tr-TR",
        viewport={"width": 1280, "height": 800},
        extra_http_headers={"Accept-Language": "tr-TR,tr;q=0.9"},
    )


# ─────────────────────────────────────────────
# Main pipeline
# ─────────────────────────────────────────────
async def run(categories: list[str], limit: int = 0):
    t0 = time.time()

    async with async_playwright() as pw:
        browser, context = await make_context(pw)
        all_products = []
        seen_codes: set[str] = set()   # deduplication across categories

        for slug in categories:
            log.info(f"\n{'─'*50}")
            log.info(f"CATEGORY: {slug}")
            log.info(f"{'─'*50}")

            urls = await scrape_category(context, slug, limit=limit)
            if not urls:
                log.warning(f"  {slug}: no products found.")
                continue

            log.info(f"  {len(urls)} URLs collected, fetching details...")
            products = await scrape_products_concurrent(context, urls)

            # Deduplicate by product_code
            unique = []
            dupes  = 0
            for p in products:
                code = p.get("product_code", "")
                if code and code in seen_codes:
                    dupes += 1
                    continue
                if code:
                    seen_codes.add(code)
                unique.append(p)

            if dupes:
                log.info(f"  Skipped {dupes} duplicates (already seen in previous categories)")

            log.info(f"  OK {len(unique)}/{len(urls)} unique products scraped")

            save(unique, slug)
            all_products.extend(unique)

        await browser.close()

    log.info(f"\nDone -- {len(all_products)} unique products total, {round(time.time()-t0, 1)}s")


# ─────────────────────────────────────────────
# Discovery mode — collect category_path values
# ─────────────────────────────────────────────
async def run_discovery(categories: list[str], sample: int = 3):
    t0 = time.time()
    all_paths: set[str] = set()

    async with async_playwright() as pw:
        browser, context = await make_context(pw)

        for slug in categories:
            log.info(f"Discovery: {slug}")
            urls = await scrape_category(context, slug, limit=sample)
            if not urls:
                continue
            products = await scrape_products_concurrent(context, urls)
            for p in products:
                if p.get("category_path"):
                    all_paths.add(p["category_path"])

        await browser.close()

    out = OUTPUT_DIR / "penti_category_paths.json"
    sorted_paths = sorted(all_paths)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(sorted_paths, f, ensure_ascii=False, indent=2)

    log.info(f"\nDiscovery done -- {len(sorted_paths)} unique paths, {round(time.time()-t0, 1)}s")
    log.info(f"-> {out}")
    for p in sorted_paths:
        print(p)


# ─────────────────────────────────────────────
# CLI
# ─────────────────────────────────────────────
if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Penti.com scraper")
    ap.add_argument("--category",  "-c", default=None, help="Single category slug (e.g. sutyen)")
    ap.add_argument("--limit",     "-l", type=int, default=0, help="Max products per category (0 = all)")
    ap.add_argument("--discovery", "-d", action="store_true", help="Collect category_path values (3 products per category)")
    ap.add_argument("--sample",    "-s", type=int, default=3, help="Products per category in discovery mode")
    args = ap.parse_args()

    cats = [args.category] if args.category else CATEGORIES

    if args.discovery:
        asyncio.run(run_discovery(cats, sample=args.sample))
    else:
        asyncio.run(run(cats, limit=args.limit))
