"""
Merge all scraped Penti JSON files into upload-ready category groups.
Groups are based on Ozon type_id mapping.

Location: scripts/penti_merge.py
Output: data/penti/upload/{category_name}.json

Usage:
    python3 scripts/penti_merge.py
"""

import json
import glob
import os
from pathlib import Path
from collections import defaultdict

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR     = PROJECT_ROOT / "data" / "penti"
UPLOAD_DIR   = DATA_DIR / "upload"
MAPPING_FILE = DATA_DIR / "ozon_category_mapping.json"

# Penti slug -> upload group name
SLUG_TO_GROUP = {
    # Women bra
    "destekli-sutyen":          "women_bra",
    "toparlayici-sutyen":        "women_bra",
    "emzirme-sutyeni":           "women_bra",
    "balensiz-sutyen":           "women_bra",
    "straplez-sutyen":           "women_bra",
    "dikissiz-sutyen":           "women_bra",
    "dantelli-sutyen":           "women_bra",
    "lotus-sutyen":              "women_bra",
    "dekolte-sutyen":            "women_bra",
    "tshirt-bra":                "women_bra",
    "iz-birakmaz-sutyen":        "women_bra",
    "basic-sutyenler":           "women_bra",
    "pamuklu-sutyen":            "women_bra",
    "balenli-sutyen":            "women_bra",
    "desteksiz-sutyen":          "women_bra",
    "ucgen-sutyen":              "women_bra",
    "ilk-sutyenim":              "women_bra",
    "privee-sutyen":             "women_bra",
    "bustiyer":                  "women_bra",
    # Women sports bra
    "hafif-destek-spor-sutyeni": "women_sports_bra",
    "orta-destek-spor-sutyeni":  "women_sports_bra",
    "yuksek-destek-spor-sutyeni":"women_sports_bra",
    # Women underwear
    "slip-kulot":                "women_underwear",
    "hamile-kulodu":             "women_underwear",
    "string-kulot":              "women_underwear",
    "hipster-kulot":             "women_underwear",
    "brazilian-kulot":           "women_underwear",
    "v-sekilli-kulot":           "women_underwear",
    "dantelli-kulot":            "women_underwear",
    "boxer-kulot":               "women_underwear",
    "dikissiz-kulot":            "women_underwear",
    "yuksek-bel-kulot":          "women_underwear",
    "pamuklu-kulot":             "women_underwear",
    "lazer-kesim-kulot":         "women_underwear",
    "buyuk-beden-kulot":         "women_underwear",
    "privee-kulot":              "women_underwear",
    "regl-destek-kulodu":        "women_underwear",
    "tanga-kulot":               "women_underwear",
    "bodysuit":                  "women_underwear",
    "babydoll-bodysuit":         "women_underwear",
    "jartiyer":                  "women_underwear",
    "kombinezon-jupon":          "women_underwear",
    "korse":                     "women_underwear",
    "tanga-korse":               "women_underwear",
    # Women corset
    "bralet-top":                "women_bra",
    "atlet-body":                "women_underwear",
    # Women pyjamas
    "sortlu-pijama-takimi":      "women_pyjamas",
    "ekose-pijama-takimi":       "women_pyjamas",
    "kadife-pijama-takimi":      "women_pyjamas",
    "saten-pijama-takimi":       "women_pyjamas",
    "penye-pijama-takimi":       "women_pyjamas",
    "fitilli-pijama-takimi":     "women_pyjamas",
    "cizgili-pijama-takimi":     "women_pyjamas",
    "kapri-pijama-takimi":       "women_pyjamas",
    "gomlek-pantolon-pijama-takimi": "women_pyjamas",
    "hamile-pijama-takimi":      "women_pyjamas",
    "pamuklu-pijama-takimi":     "women_pyjamas",
    "termal-pijama-takimi":      "women_pyjamas",
    "hamile-pijama-ustu":        "women_pyjamas",
    "hamile-pijama-alti":        "women_pyjamas",
    "ev-giyim-tisort":           "women_pyjamas",
    "ev-giyim-sweatshirt":       "women_pyjamas",
    "ev-giyim-atlet":            "women_pyjamas",
    "ev-giyim-sort":             "women_pyjamas",
    "ev-giyim-pantolon":         "women_pyjamas",
    "ev-giyim-bot":              "women_pyjamas",
    "ozel-koleksiyon-ev-giyim":  "women_pyjamas",
    "gelin-koleksiyonu-ev-giyim":"women_pyjamas",
    "ic-giyim-gelin-koleksiyonu":"women_pyjamas",
    "privee-jartiyer":           "women_pyjamas",
    # Women nightgown
    "ev-giyim-dantelli-saten-gecelik": "women_nightgown",
    "ev-giyim-termal-gecelik":   "women_nightgown",
    "ev-giyim-pamuklu-gecelik":  "women_nightgown",
    "buyuk-beden-gecelik":       "women_nightgown",
    "ev-giyim-hamile-geceligi":  "women_nightgown",
    # Women robe
    "termal-sabahlik":           "women_robe",
    "privee-elbise-sabahlik":    "women_robe",
    "ev-giyim-hamile-sabahlik":  "women_robe",
    "ev-giyim-terlik":           "women_robe",
    "ev-giyim-cetik":            "women_robe",
    # Women leggings / active
    "hafif-destek-tayt":         "women_leggings",
    "orta-destek-tayt":          "women_leggings",
    "guclu-destek-tayt":         "women_leggings",
    "kadin-push-up-tayt":        "women_leggings",
    "kadin-toparlayici-tayt":    "women_leggings",
    "kadin-hamile-tayt":         "women_leggings",
    "miracle-tayt":              "women_leggings",
    "kadin-fitilli-tayt":        "women_leggings",
    "kadin-siyah-tayt":          "women_leggings",
    "termal-tayt-gunluk-giyim":  "women_leggings",
    "kadin-biker-tayt":          "women_leggings",
    "kadin-ispanyol-paca-tayt":  "women_leggings",
    "yoga-tayti":                "women_leggings",
    "kadin-sort":                "women_leggings",
    "jegging":                   "women_leggings",
    # Women casual / tops
    "oversize-tisort":           "women_casual",
    "basic-tisort":              "women_casual",
    "slim-fit-tisort":           "women_casual",
    "modal-tisort":              "women_casual",
    "regular-tisort":            "women_casual",
    "crop-tisort":               "women_casual",
    "oversize-sweatshirt":       "women_casual",
    "basic-sweatshirt":          "women_casual",
    "crop-sweatshirt":           "women_casual",
    "jogger-esofman-alti":       "women_casual",
    "duz-esofman-alti":          "women_casual",
    "straight-pantolon":         "women_casual",
    "flare-pantolon":            "women_casual",
    "skinny-pantolon":           "women_casual",
    "wide-leg-pantolon":         "women_casual",
    "etek":                      "women_casual",
    "sort":                      "women_casual",
    "elbise-tulum":              "women_casual",
    # Women thermal
    "termal-ev-giyim":           "women_thermal",
    "termal-ic-giyim":           "women_thermal",
    "termal-dis-giyim":          "women_thermal",
    "termal-atlet":              "women_thermal",
    "ev-giyim-termal-pijama-alti": "women_thermal",
    "ev-giyim-termal-ust":       "women_thermal",
    # Women pantyhose
    "ince-kulotlu-coraplar":     "women_pantyhose",
    "premier-kulotlu-coraplar":  "women_pantyhose",
    "file-kulotlu-coraplar":     "women_pantyhose",
    "kadin-hamile-buyuk-beden-kulotlu-corap": "women_pantyhose",
    "opak-termal-coraplar":      "women_pantyhose",
    "termal-corap":              "women_pantyhose",
    "stop-corap":                "women_pantyhose",
    # Women socks
    "jartiyer-corap":            "women_socks",
    "diz-ustu-corap":            "women_socks",
    "diz-alti-corap":            "women_socks",
    "soket-corap-kadin":         "women_socks",
    "babet-coraplar":            "women_socks",
    "patik-kisa-corap":          "women_socks",
    "sneaker-corap":             "women_socks",
    "ev-corabi":                 "women_socks",
    "yoga-spor-corap":           "women_socks",
    "ev-giyim-patik-corap":      "women_socks",
    "ev-giyim-soket-corap":      "women_socks",
    "coklu-paket-ince-corap":    "women_socks",
    "coklu-paket-soket-coraplar":"women_socks",
    "coklu-paket-sneaker-coraplari": "women_socks",
    "coklu-paket-patik-kisa-coraplar": "women_socks",
    "coklu-paket-babet-coraplar":"women_socks",
    # Women swimwear
    "tankini":                   "women_swimwear",
    "toparlayici-mayo":          "women_swimwear",
    "balenli-mayo":              "women_swimwear",
    "balensiz-mayo":             "women_swimwear",
    "dolgulu-mayo":              "women_swimwear",
    "buyuk-beden-mayo":          "women_swimwear",
    "tek-omuz-mayo":             "women_swimwear",
    "straplez-mayo":             "women_swimwear",
    "etekli-mayo":               "women_swimwear",
    "kadin-mayokini":            "women_swimwear",
    # Women bikini
    "bikini-alti-sort":          "women_bikini",
    "bikini-alti-etekli":        "women_bikini",
    "brazilian-bikini-alti":     "women_bikini",
    "bikini-ust-toparlayici":    "women_bikini",
    "destekli-bikini-ustu":      "women_bikini",
    "bikini-ustu-balenli":       "women_bikini",
    "bikini-ustu-balensiz":      "women_bikini",
    "straplez-bikini-ustu":      "women_bikini",
    "ucgen-bikini-ustu":         "women_bikini",
    "buyuk-beden-bikini-ustu":   "women_bikini",
    "halter-yaka-bikini-ustu":   "women_bikini",
    "bikini-alti-yuksek-bel":    "women_bikini",
    "bikini-alti-orta-bel":      "women_bikini",
    "bikini-alti-dusuk-bel":     "women_bikini",
    "bikini-alti-kapali-kesim":  "women_bikini",
    "bikini-alti-normal-kesim":  "women_bikini",
    "bikini-alti-acik-kesim":    "women_bikini",
    "v-kesim-bikini-alti":       "women_bikini",
    "tanga-bikini-alti":         "women_bikini",
    "regl-destek-bikini":        "women_bikini",
    # Women beach
    "plaj-gomlek":               "women_beachwear",
    "plaj-pantolon":             "women_beachwear",
    "plaj-top":                  "women_beachwear",
    "kadin-deniz-sortu":         "women_beachwear",
    "plaj-sort":                 "women_beachwear",
    "plaj-etek":                 "women_beachwear",
    "plaj-giyim-keten-urunler":  "women_beachwear",
    "plaj-giyim-buyuk-beden":    "women_beachwear",
    "kaftan":                    "women_beachwear",
    "plaj-elbise":               "women_beachwear",
    "pareo":                     "women_beachwear",
    "kimono":                    "women_beachwear",
    # Men
    "boxer":                     "men_underwear",
    "slip":                      "men_underwear",
    "erkek-atlet":               "men_underwear",
    "erkek-gorunmez-corap":      "men_socks",
    "deniz-sortu":               "men_swimwear",
    "patik-corap":               "men_socks",
    "erkek-pijama-takimi":       "men_pyjamas",
    "erkek-uzun-kollu-pijama-takimi": "men_pyjamas",
    "erkek-kisa-kollu-pijama-takimi": "men_pyjamas",
    "pijama-ustu-esofman":       "men_pyjamas",
    "pijama-alti-esofman":       "men_pyjamas",
    "erkek-soket-corap":         "men_socks",
    "erkek-termal":              "men_thermal",
    # Kids girls
    "kiz-cocuk-boxer":           "kids_girls_underwear",
    "kiz-cocuk-atlet":           "kids_girls_underwear",
    "kiz-cocuk-kulot":           "kids_girls_underwear",
    "kiz-cocuk-iclik":           "kids_girls_underwear",
    "kiz-cocuk-bustiyer":        "kids_girls_underwear",
    "kiz-cocuk-corap-kulotlu":   "kids_girls_socks",
    "kiz-cocuk-corap-babet-suba":"kids_girls_socks",
    "kiz-cocuk-corap-soket":     "kids_girls_socks",
    "kiz-cocuk-corap-kisa-patik":"kids_girls_socks",
    "kiz-cocuk-corap-diz-alti":  "kids_girls_socks",
    "kiz-cocuk-pijama-set":      "kids_girls_pyjamas",
    "kiz-cocuk-gomlek-set":      "kids_girls_pyjamas",
    "kiz-cocuk-gecelik":         "kids_girls_pyjamas",
    "kiz-cocuk-mayo":            "kids_girls_swimwear",
    "kiz-cocuk-mayokini":        "kids_girls_swimwear",
    "kiz-cocuk-bikini":          "kids_girls_swimwear",
    "kiz-cocuk-yuzme-giyim":     "kids_girls_swimwear",
    "kiz-cocuk-yuzucu-ust-alt":  "kids_girls_swimwear",
    "kiz-cocuk-plaj-giyim":      "kids_girls_swimwear",
    "kiz-cocuk-elbise-kaftan":   "kids_girls_swimwear",
    # Kids boys
    "erkek-cocuk-slip":          "kids_boys_underwear",
    "erkek-cocuk-boxer":         "kids_boys_underwear",
    "erkek-cocuk-atlet":         "kids_boys_underwear",
    "erkek-cocuk-iclik":         "kids_boys_underwear",
    "erkek-cocuk-kulot":         "kids_boys_underwear",
    "erkek-cocuk-patik-corap":   "kids_boys_socks",
    "erkek-cocuk-sneaker-corap": "kids_boys_socks",
    "erkek-cocuk-soket-corap":   "kids_boys_socks",
    "gorunmez-coraplar":         "kids_boys_socks",
    "erkek-cocuk-pijama-takimi": "kids_boys_pyjamas",
    "erkek-cocuk-gomlek-pijama-takimi": "kids_boys_pyjamas",
    "erkek-cocuk-boxer-mayo":    "kids_boys_swimwear",
    "erkek-cocuk-yuzucu-ust":    "kids_boys_swimwear",
    "erkek-cocuk-deniz-sortu":   "kids_boys_swimwear",
    # Kids thermal
    "cocuk-termal":              "kids_thermal",
}

# Human-readable group names for display
GROUP_LABELS = {
    "women_bra":           "Women - Bra",
    "women_sports_bra":    "Women - Sports Bra",
    "women_underwear":     "Women - Underwear",
    "women_pyjamas":       "Women - Pyjamas",
    "women_nightgown":     "Women - Nightgown",
    "women_robe":          "Women - Robe",
    "women_leggings":      "Women - Leggings & Active",
    "women_casual":        "Women - Casual Wear",
    "women_thermal":       "Women - Thermal",
    "women_pantyhose":     "Women - Pantyhose",
    "women_socks":         "Women - Socks",
    "women_swimwear":      "Women - Swimwear",
    "women_bikini":        "Women - Bikini",
    "women_beachwear":     "Women - Beachwear",
    "men_underwear":       "Men - Underwear",
    "men_pyjamas":         "Men - Pyjamas",
    "men_socks":           "Men - Socks",
    "men_swimwear":        "Men - Swimwear",
    "men_thermal":         "Men - Thermal",
    "kids_girls_underwear":"Kids Girls - Underwear",
    "kids_girls_socks":    "Kids Girls - Socks",
    "kids_girls_pyjamas":  "Kids Girls - Pyjamas",
    "kids_girls_swimwear": "Kids Girls - Swimwear",
    "kids_boys_underwear": "Kids Boys - Underwear",
    "kids_boys_socks":     "Kids Boys - Socks",
    "kids_boys_pyjamas":   "Kids Boys - Pyjamas",
    "kids_boys_swimwear":  "Kids Boys - Swimwear",
    "kids_thermal":        "Kids - Thermal",
}


def extract_slug(filename: str) -> str:
    base = os.path.basename(filename)
    return base.replace("penti_", "").rsplit("_202", 1)[0]


def main():
    UPLOAD_DIR.mkdir(exist_ok=True)

    # Load all scraped JSON files
    files = glob.glob(str(DATA_DIR / "penti_*.json"))
    files = [f for f in files if not any(x in f for x in
             ["debug", "category", "mapping", "paths", "scrape"])]

    print(f"Loading {len(files)} JSON files...")

    # Group products by upload category
    groups: dict[str, list[dict]] = defaultdict(list)
    seen_codes: set[str] = set()
    skipped_no_group = []
    skipped_duplicate = 0

    for fpath in sorted(files):
        slug = extract_slug(fpath)
        group = SLUG_TO_GROUP.get(slug)

        if not group:
            skipped_no_group.append(slug)
            continue

        products = json.load(open(fpath, encoding="utf-8"))
        for p in products:
            code = p.get("product_code", "")
            if code and code in seen_codes:
                skipped_duplicate += 1
                continue
            if code:
                seen_codes.add(code)
            groups[group].append(p)

    # Save each group
    print(f"\n{'='*60}")
    print(f"{'GROUP':<30} {'PRODUCTS':>8}  FILE")
    print(f"{'='*60}")

    total = 0
    for group in sorted(groups.keys()):
        products = groups[group]
        label    = GROUP_LABELS.get(group, group)
        out_path = UPLOAD_DIR / f"{group}.json"

        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(products, f, ensure_ascii=False, indent=2)

        print(f"  {label:<30} {len(products):>6}  {out_path.name}")
        total += len(products)

    print(f"{'='*60}")
    print(f"  {'TOTAL':<30} {total:>6}")
    print(f"\nDuplicates removed: {skipped_duplicate}")

    if skipped_no_group:
        unique_no_group = sorted(set(skipped_no_group))
        print(f"Slugs without group mapping ({len(unique_no_group)}): {unique_no_group}")

    print(f"\nUpload files saved to: {UPLOAD_DIR}")


if __name__ == "__main__":
    main()
