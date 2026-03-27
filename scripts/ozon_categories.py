"""
Ozon Seller API -- Category mapping
Location: scripts/ozon_categories.py
Output: data/penti/ozon_category_mapping.json

Usage:
    python3 scripts/ozon_categories.py
"""

import os
import json
import requests
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env")

API_KEY   = os.getenv("OZON_API_KEY")
CLIENT_ID = os.getenv("OZON_CLIENT_ID")
BASE_URL  = "https://api-seller.ozon.ru"

HEADERS = {
    "Client-Id":    CLIENT_ID,
    "Api-Key":      API_KEY,
    "Content-Type": "application/json",
}

# Penti slug -> Ozon category name (verified from API)
PENTI_TO_OZON = {
    "sutyen":            "Бюстгальтер",
    "kulot":             "Трусы",
    "bralet-top":        "Бюстгальтер",
    "bustiyer":          "Корсет",
    "korse":             "Корсет",
    "babydoll-bodysuit": "Трусы",
    "jartiyer":          "Трусы",
    "kombinezon-jupon":  "Трусы",
    "atlet-body":        "Майка бельевая",
    "pijama-takimi":     "Пижама",
    "kadin-pijama":      "Пижама",
    "pijama-ustu":       "Пижама",
    "pijama-alti":       "Пижама",
    "elbise-gecelik":    "Ночная сорочка",
    "sabahlik-hirka":    "Халат",
    "tayt":              "Легинсы",       # Note: Ozon uses Легинсы not Леггинсы
    "kulotlu-corap":     "Колготки",
    "soket-corap-kadin": "Носки",
    "diz-ustu-corap":    "Носки",
    "bikini":            "Купальник",
    "kadin-mayo":        "Купальник",
    "kadin-mayokini":    "Купальник",
    "erkek-ic-giyim":    "Трусы",
    "erkek-corap":       "Носки",
    "erkek-pijama":      "Пижама",
    # Kids -- mapped directly by type_id, searched by name
    "kiz-cocuk":         "Пижама для малышей",
    "erkek-cocuk":       "Пижама для малышей",
}


def get_categories() -> list:
    resp = requests.post(
        f"{BASE_URL}/v1/description-category/tree",
        headers=HEADERS,
        json={"language": "RU"},
    )
    resp.raise_for_status()
    return resp.json().get("result", [])


def flatten_categories(tree: list, parent: str = "", parent_cat_id=None) -> list:
    flat = []
    for node in tree:
        name       = node.get("category_name") or node.get("type_name", "")
        cat_id     = node.get("description_category_id") or parent_cat_id
        type_id    = node.get("type_id")
        full_path  = f"{parent} > {name}" if parent else name

        flat.append({
            "cat_id":   cat_id,
            "type_id":  type_id,
            "name":     name,
            "path":     full_path,
            "disabled": node.get("disabled", False),
        })
        if node.get("children"):
            flat.extend(flatten_categories(node["children"], full_path, cat_id))
    return flat


def find_best(flat: list, search: str):
    term = search.lower()
    matches = [
        c for c in flat
        if term in c["name"].lower()
        and not c["disabled"]
        and c["type_id"] is not None
    ]
    if not matches:
        return None
    return min(matches, key=lambda x: len(x["path"]))


def get_attributes(cat_id, type_id) -> list:
    resp = requests.post(
        f"{BASE_URL}/v1/description-category/attribute",
        headers=HEADERS,
        json={
            "description_category_id": cat_id,
            "type_id":                 type_id,
            "language":                "RU",
        },
    )
    if resp.status_code != 200:
        return []
    return [
        {
            "id":       a["id"],
            "name":     a["name"],
            "required": a.get("is_required", False),
            "type":     a.get("type", ""),
        }
        for a in resp.json().get("result", [])
        if a.get("is_required")
    ]


def main():
    print("Fetching Ozon category tree...")
    tree = get_categories()
    flat = flatten_categories(tree)
    print(f"Total categories: {len(flat)}\n")

    mapping = {}

    for slug, search in PENTI_TO_OZON.items():
        best = find_best(flat, search)
        if not best:
            print(f"[{slug}] '{search}' -- NO MATCH")
            continue

        attrs = get_attributes(best["cat_id"], best["type_id"])

        print(f"[{slug}]")
        print(f"  Ozon: {best['path']}")
        print(f"  cat_id={best['cat_id']}  type_id={best['type_id']}")
        print(f"  Required fields: {[a['name'] for a in attrs]}")
        print()

        mapping[slug] = {
            "ozon_category_id": best["cat_id"],
            "ozon_type_id":     best["type_id"],
            "ozon_path":        best["path"],
            "required_attrs":   attrs,
        }

    out = Path(__file__).parent.parent / "data" / "penti" / "ozon_category_mapping.json"
    out.parent.mkdir(exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(mapping, f, ensure_ascii=False, indent=2)
    print(f"\nMapping saved -> {out}")
    print(f"Matched: {len(mapping)}/{len(PENTI_TO_OZON)} categories")


if __name__ == "__main__":
    main()
