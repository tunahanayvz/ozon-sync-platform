"""
Translate Penti product names and descriptions to Russian.
Uses deep-translator (Google Translate, no API key needed).
Saves translation cache to avoid re-translating same products.

Location: scripts/penti_translate.py
Input:  data/penti/upload/{group}.json
Output: data/penti/translated/{group}.json
Cache:  data/penti/translation_cache.json

Usage:
    python3 scripts/penti_translate.py                    # translate all groups
    python3 scripts/penti_translate.py --group women_bra  # single group
    python3 scripts/penti_translate.py --limit 10         # test mode
"""

import json
import time
import argparse
import logging
from pathlib import Path
from deep_translator import GoogleTranslator

PROJECT_ROOT   = Path(__file__).resolve().parent.parent
UPLOAD_DIR     = PROJECT_ROOT / "data" / "penti" / "upload"
TRANSLATED_DIR = PROJECT_ROOT / "data" / "penti" / "translated"
CACHE_FILE     = PROJECT_ROOT / "data" / "penti" / "translation_cache.json"
LOG_DIR        = PROJECT_ROOT / "logs"

LOG_DIR.mkdir(parents=True, exist_ok=True)
TRANSLATED_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_DIR / "penti_translate.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
log = logging.getLogger("translate")

translator = GoogleTranslator(source="tr", target="ru")


# ─────────────────────────────────────────────
# Cache
# ─────────────────────────────────────────────
def load_cache() -> dict:
    if CACHE_FILE.exists():
        return json.loads(CACHE_FILE.read_text(encoding="utf-8"))
    return {}


def save_cache(cache: dict):
    CACHE_FILE.write_text(
        json.dumps(cache, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )


# ─────────────────────────────────────────────
# Translate with cache
# ─────────────────────────────────────────────
def clean_description(text: str) -> str:
    """Remove boilerplate lines from Penti product descriptions."""
    if not text:
        return ""
    lines = text.split("\n")
    cleaned = []
    skip_phrases = [
        "ürün açıklaması",
        "hepsi testi geçti",
        "ürün özellikleri",
    ]
    for line in lines:
        line_stripped = line.strip()
        if not line_stripped:
            continue
        if any(phrase in line_stripped.lower() for phrase in skip_phrases):
            continue
        cleaned.append(line_stripped)
    return " ".join(cleaned)


def translate(text: str, cache: dict) -> str:
    if not text or not text.strip():
        return ""

    text = text.strip()

    # Return from cache if exists
    if text in cache:
        return cache[text]

    # Translate
    try:
        result = translator.translate(text)
        cache[text] = result
        time.sleep(0.1)  # be gentle with the API
        return result
    except Exception as e:
        log.warning(f"  Translation failed: {e} -- keeping original")
        return text


# ─────────────────────────────────────────────
# Process a single group file
# ─────────────────────────────────────────────
def translate_group(group: str, cache: dict, limit: int = 0) -> int:
    input_file  = UPLOAD_DIR / f"{group}.json"
    output_file = TRANSLATED_DIR / f"{group}.json"

    if not input_file.exists():
        log.warning(f"  File not found: {input_file}")
        return 0

    products = json.loads(input_file.read_text(encoding="utf-8"))

    if limit:
        products = products[:limit]

    translated = []
    cache_hits = 0
    api_calls  = 0

    for i, p in enumerate(products):
        original_name = p.get("name", "")
        original_desc = clean_description(p.get("description", ""))

        # Check if already in cache before translating
        name_cached = original_name in cache
        desc_cached = original_desc in cache

        name_ru = translate(original_name, cache)
        desc_ru = translate(original_desc, cache)

        if name_cached:
            cache_hits += 1
        else:
            api_calls += 1

        if desc_cached:
            cache_hits += 1
        else:
            api_calls += 1

        p["name_ru"]        = name_ru
        p["description_ru"] = desc_ru
        translated.append(p)

        if (i + 1) % 50 == 0 or (i + 1) == len(products):
            log.info(f"  [{group}] {i+1}/{len(products)} -- cache hits: {cache_hits}, api calls: {api_calls}")
            save_cache(cache)  # save periodically

    output_file.write_text(
        json.dumps(translated, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )
    log.info(f"  Saved -> {output_file} ({len(translated)} products)")
    return len(translated)


# ─────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────
def main():
    ap = argparse.ArgumentParser(description="Translate Penti products to Russian")
    ap.add_argument("--group",  "-g", default=None, help="Single group name (e.g. women_bra)")
    ap.add_argument("--limit",  "-l", type=int, default=0, help="Test mode: max products per group")
    args = ap.parse_args()

    cache = load_cache()
    log.info(f"Cache loaded: {len(cache)} entries")

    if args.group:
        groups = [args.group]
    else:
        groups = sorted([f.stem for f in UPLOAD_DIR.glob("*.json")])

    log.info(f"Groups to translate: {len(groups)}")

    total = 0
    for group in groups:
        log.info(f"\n--- {group} ---")
        count = translate_group(group, cache, limit=args.limit)
        total += count

    save_cache(cache)
    log.info(f"\nDone -- {total} products translated, cache size: {len(cache)}")


if __name__ == "__main__":
    main()
