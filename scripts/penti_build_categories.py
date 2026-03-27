"""
Build optimal scrape category list:
- Keep only leaf categories (no children) to avoid duplicate products
- Remove non-product pages (accessories, filters, campaigns)
- Output: data/penti/penti_scrape_categories.json

Location: scripts/penti_build_categories.py
Usage:
    python3 scripts/penti_build_categories.py
"""

import json
import re
from pathlib import Path

TREE_FILE = Path(__file__).parent.parent / "data" / "penti" / "penti_category_tree.json"
OUT_FILE  = Path(__file__).parent.parent / "data" / "penti" / "penti_scrape_categories.json"

# Slugs that are parent containers -- skip, children cover all products
KNOWN_PARENTS = {
    "sutyen", "kulot", "kadin-ic-giyim",
    "kadin-ev-giyim", "kadin-pijama", "pijama-takimi",
    "pijama-ustu", "pijama-alti", "elbise-gecelik", "sabahlik-hirka",
    "tayt", "sporcu-sutyeni",
    "kulotlu-corap", "kadin-corap", "coklu-paket-coraplar",
    "bikini", "bikini-ustu", "bikini-alti", "kadin-mayo", "kadin-plaj",
    "plaj-giyim",
    "erkek-ic-giyim", "erkek-ev-giyim", "erkek-corap", "erkek-pijama",
    "kiz-cocuk", "erkek-cocuk",
    "kiz-cocuk-ic-giyim", "kiz-cocuk-pijama-modelleri", "kiz-cocuk-corap",
    "erkek-cocuk-ic-giyim", "erkek-cocuk-pijama", "erkek-cocuk-corap",
    "yuzme-ve-plaj-giyim", "erkek-cocuk-yuzme-ve-plaj-giyim",
    "kadin", "erkek", "cocuk", "kadin-aktif-gunluk-giyim",
    "gunluk-giyim", "pentimen", "pentiyoung",
    "kadin-gelin-koleksiyonu", "hamile-koleksiyonu",
    "tum-termal-urunler", "privee",
    "sort-etek", "pantolon", "atlet-tisort", "sweatshirt-hirka", "esofman-alti",
}

# Skip entirely -- not real product categories
SKIP_SLUGS = {
    # Accessories / non-clothing
    "taki-sac-aksesuarlari", "sapka-kadin", "maske-koruyucu",
    "kadin-aksesuar", "erkek-plaj-aksesuar", "ic-giyim-aksesuarlari",
    "diger-aksesuarlar", "kiz-cocuk-aksesuar", "erkek-cocuk-aksesuar",
    "kis-aksesuarlari", "uyku-gozlugu", "plaj-aksesuarlari",
    "plaj-sapka", "plaj-terlik", "plaj-canta", "plaj-havlu",
    "erkek-panduf-ev-terligi", "erkek-cocuk-panduf-ev-terligi",
    "kiz-cocuk-panduf-ev-corabi",
    "erkek-cocuk-uyku-aksesuarlari", "kiz-cocuk-uyku-aksesuarlari",
    "ruzgarlik", "canta", "vucut-spreyi", "terlik-kadin",
    "eldiven", "atki", "bere",
    # Outlet / campaign pages
    "indirimdekiler", "yeni-sezon-urunleri",
    "kiz-cocuk-outlet", "erkek-cocuk-outlet",
    "pijama-partisi-kadin", "pijama-partisi-erkek",
    "pijama-partisi-cocuk", "pijama-partisi",
    "aktif-giyim-mid-season", "mid-season",
    "aksesuar-midseason", "aksesuar-yeni-sezon",
    "aktif-rahat-giyim-yeni-sezon", "corap-yeni-sezon",
    "ev-giyim-yeni-sezon", "ic-giyim-yeni-sezon",
    "plaj-yeni-sezon", "corap-midseason", "cocuk-midseason",
    "erkek-midseason", "ev-giyim-midseason", "ic-giyim-midseason",
    # Promo collections
    "flora", "penti-aging", "kasmir-urunler", "cupsecret", "hic-camasiri",
    "bra-guide", "damat-urunleri",
    # Kids sports / casual (hard to map on Ozon)
    "kiz-cocuk-sweatshirt", "kiz-cocuk-tayt", "kiz-cocuk-pantolon-jogger",
    "erkek-cocuk-sweatshirt-sabahlik", "erkek-cocuk-aktif-giyim",
    # Duplicate color sub-slug for men's atlet
    "erkek-beyaz-atlet",
    # Top-level size/denye filter pages
    "5-den", "6-den", "7-den", "10-den", "15-den", "20-den", "30-den",
    "40-den", "50-den", "60-den", "70-den", "80-den", "90-den",
    "100-den", "120-den", "150-den", "180-den", "200-den", "300-den",
    "70-beden-sutyen", "75-beden-sutyen", "75b-sutyen",
    "80-beden-sutyen", "80b-sutyen", "85-beden-sutyen",
    "90-beden-sutyen", "95-beden-sutyen", "100-beden-sutyen",
    # Final cleanup -- parent containers or hard-to-map items
    "erkek-plaj", "coklu-paket",
    "erkek-cocuk-tulum", "kiz-cocuk-tulum",
    "kiz-cocuk-sabahlik-sweatshirt",
    "Jartiyer-Corap", "Kulot", "Kulotlu-Corap",
    # Parent containers with no direct products
    "buyuk-beden",
}

SKIP_PATTERNS = [
    r"[A-Z]",
    r"^(siyah|beyaz|kirmizi|mavi|pembe|ten|lacivert|mor|yesil|sari|gri|krem|bej)-",
]


def should_skip(slug: str) -> bool:
    if slug in SKIP_SLUGS:
        return True
    for pattern in SKIP_PATTERNS:
        if re.search(pattern, slug):
            return True
    return False


def main():
    with open(TREE_FILE, encoding="utf-8") as f:
        tree = json.load(f)

    # All slugs that appear as someone's parent
    all_parent_slugs = set()
    for cat in tree:
        if cat.get("parent"):
            all_parent_slugs.add(cat["parent"])
    all_parent_slugs |= KNOWN_PARENTS

    kept = []
    skipped_parent = []
    skipped_noise  = []

    for cat in tree:
        slug = cat["slug"]
        if should_skip(slug):
            skipped_noise.append(slug)
        elif slug in all_parent_slugs:
            skipped_parent.append(slug)
        else:
            kept.append(cat)

    with open(OUT_FILE, "w", encoding="utf-8") as f:
        json.dump(kept, f, ensure_ascii=False, indent=2)

    print(f"Total:                    {len(tree)}")
    print(f"Kept (leaf categories):   {len(kept)}")
    print(f"Skipped (parents):        {len(skipped_parent)}")
    print(f"Skipped (noise/filters):  {len(skipped_noise)}")

    print("\n=== LEAF CATEGORIES TO SCRAPE ===")
    for c in kept:
        parent_info = f"  <- {c.get('parent', '')}" if c.get("parent") else ""
        print(f"  {c['slug']:50}  {c['name']}{parent_info}")

    print(f"\n-> {OUT_FILE}")

    print("\n=== CATEGORIES LIST FOR SCRAPER ===")
    print("CATEGORIES = [")
    for c in kept:
        print(f'    "{c["slug"]}",')
    print("]")


if __name__ == "__main__":
    main()
