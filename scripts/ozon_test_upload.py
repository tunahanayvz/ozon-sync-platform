"""
Ozon Seller API -- Test upload script
"""

import json
import os
import requests
import time
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env")

API_KEY   = os.getenv("OZON_API_KEY")
CLIENT_ID = os.getenv("OZON_CLIENT_ID")

HEADERS = {
    "Client-Id":    CLIENT_ID,
    "Api-Key":      API_KEY,
    "Content-Type": "application/json",
}

MARGIN_MULTIPLIER = 3.5
USD_TRY_RATE      = 44.16

COLOR_MAP = {
    # Single word colors
    "Siyah":          "Черный",
    "Beyaz":          "Белый",
    "Pembe":          "Розовый",
    "Kırmızı":        "Красный",
    "Mavi":           "Синий",
    "Lacivert":       "Темно-синий",
    "Yeşil":          "Зеленый",
    "Sarı":           "Желтый",
    "Gri":            "Серый",
    "Bej":            "Бежевый",
    "Kahverengi":     "Коричневый",
    "Mor":            "Фиолетовый",
    "Lila":           "Сиреневый",
    "Turuncu":        "Оранжевый",
    "Krem":           "Кремовый",
    "Mint":           "Мятный",
    "Vizon":          "Бежево-розовый",
    "Ten":            "Телесный",
    "Ekru":           "Экрю",
    "Seramik":        "Молочный",
    "Kırık":          "Молочный",
    "Optik":          "Белый",
    "Bordo":          "Бордовый",
    "Fuşya":          "Фуксия",
    "Indigo":         "Темно-синий",
    # Two word colors
    "Parlak Kırmızı": "Красный",
    "Açık Pembe":     "Светло-розовый",
    "Açık Mavi":      "Голубой",
    "Açık Yeşil":     "Светло-зеленый",
    "Açık Lila":      "Сиреневый",
    "Açık Bej":       "Светло-бежевый",
    "Açık Gri":       "Светло-серый",
    "Koyu Mavi":      "Темно-синий",
    "Koyu Yeşil":     "Темно-зеленый",
    "Koyu Gri":       "Темно-серый",
    "Koyu Mor":       "Фиолетовый",
    "Koyu Pembe":     "Темно-розовый",
    "Koyu Kırmızı":   "Бордовый",
    "Koyu İndigo":    "Темно-синий",
    "Optik Beyaz":    "Белый",
    "Pastel Pembe":   "Светло-розовый",
    "Pastel Mavi":    "Голубой",
    "Pastel Sarı":    "Светло-желтый",
    "Pastel Yeşil":   "Светло-зеленый",
    "Parlak Sarı":    "Желтый",
    "Parlak Mor":     "Фиолетовый",
    "Parlak Pembe":   "Фуксия",
    # Extra colors
    "Renkli":         "Разноцветный",
    "Gül":            "Розовый",
    "Haki":           "Хаки",
    "Antrasit":       "Темно-серый",
    "Buz":            "Голубой",
    "Pudra":          "Светло-розовый",
    "Şampanya":       "Кремовый",
    "Tarçın":         "Коричневый",
    "Leylak":         "Сиреневый",
    "Turkuaz":        "Бирюзовый",
    "Gardenya":       "Молочный",
    "Bronz":          "Бронза",
    "İndigo":         "Темно-синий",
    "Krema":          "Кремовый",
    "Cream":          "Кремовый",
    "Taş":            "Светло-серый",
    "Saks":           "Голубой",
    "Petrol":         "Темно-синий",
    "Mercan":         "Коралловый",
    "Eflatun":        "Сиреневый",
    "Gümüş":          "Серебристый",
    "Sedef":          "Молочный",
    "Hardal":         "Горчичный",
    "Kiremit":        "Коричнево-красный",
    "Mürdüm":         "Бордовый",
    "Okyanus":        "Синий",
    "Duman":          "Темно-серый",
    "Kestane":        "Коричневый",
    "Taba":           "Бежевый",
    "Buğday":         "Бежевый",
    "Jade":           "Зеленый",
    "Nude":           "Телесный",
    "Marshmallow":    "Белый",
    "Açık Kahverengi":"Светло-коричневый",
    "Açık Ten":       "Телесный",
    "Açık Gül":       "Светло-розовый",
    "Açık Sarı":      "Светло-желтый",
    "Açık Turuncu":   "Оранжевый",
    "Açık Mint":      "Светло-зеленый",
    "Açık Kahve":     "Светло-коричневый",
    "Koyu Bej":       "Темно-бежевый",
    "Koyu Lila":      "Фиолетовый",
    "Koyu Indigo":    "Темно-синий",
    "Pastel Bej":     "Светло-бежевый",
    "Pastel Renkli":  "Разноцветный",
    "Parlak Vizon":   "Бежево-розовый",
    "Parlak File":    "Черный",
    "Pink":           "Розовый",
    "Red":            "Красный",
    "Blue":           "Синий",
    "Rose":           "Розовый",
    "Violet":         "Фиолетовый",
    "Silver":         "Серебристый",
    "Golden":         "Золотой",
    "Lime":           "Светло-зеленый",
    "Neon":           "Разноцветный",
    "Sorbet":         "Светло-розовый",
    "Midnight":       "Темно-синий",
    "Orkide":         "Фиолетовый",
    "Cappuccino":     "Коричневый",
    "Latte":          "Светло-коричневый",
}

# Words that are NOT colors — will be sent as empty
NON_COLOR_WORDS = {
    "Erkek", "Kız", "Basic", "Çok", "Fit", "My", "Easy", "Micro",
    "Invisible", "Pamuklu", "Lotus", "Dekoltemiz", "Bridal",
    "#İzbırakmaz", "#Hiççamaşırı", "Lift", "Crinkle", "Ribbed",
    "Deep", "Push", "Bandeau", "Relax", "Colorly", "Runner",
    "Cosmic", "Pollen", "Bow", "Sleepasaurus", "Turtle", "Navy",
}


def calculate_price(try_price):
    if not try_price:
        return 0
    return round((try_price * MARGIN_MULTIPLIER) / USD_TRY_RATE, 2)


def get_color_ru(color_tr):
    if not color_tr or color_tr in NON_COLOR_WORDS:
        return "Разноцветный"
    return COLOR_MAP.get(color_tr, "Разноцветный")


# Material dictionary IDs
MATERIAL_ID_MAP = {
    "pamuk":     62174,
    "elastan":   62208,
    "poliamid":  62024,
    "poliami̇d":  62024,
    "polyamid":  62024,
    "polyester": 62040,
    "poliester": 62040,
    "poli̇ester": 62040,
    "viskon":    61786,
    "viskoz":    61786,
    "vi̇skoz":    61786,
    "modal":     61952,
    "naylon":    61965,
    "nylon":     61965,
    "spandeks":  62096,
    "akrilik":   61748,
    "akril":     61748,
    "metalik iplik": 61937,
    "metali̇k i̇pli̇k": 61937,
    "keten":     61911,
    "ipek":      62194,
    "yun":       62196,
    "kasmir":    61869,
}

MATERIAL_RU_MAP = {
    "pamuk":     "Хлопок",
    "elastan":   "Эластан",
    "poliamid":  "Полиамид",
    "poliami̇d":  "Полиамид",
    "polyamid":  "Полиамид",
    "polyester": "Полиэстер",
    "poliester": "Полиэстер",
    "poli̇ester": "Полиэстер",
    "viskon":    "Вискоза",
    "viskoz":    "Вискоза",
    "vi̇skoz":    "Вискоза",
    "modal":     "Модал",
    "naylon":    "Нейлон",
    "nylon":     "Нейлон",
    "spandeks":  "Спандекс",
    "akrilik":   "Акрил",
    "akril":     "Акрил",
    "metalik iplik": "Металлизированная нить",
    "metali̇k i̇pli̇k": "Металлизированная нить",
}


def parse_materials(material_str: str) -> list:
    """Parse 'Pamuk %94, Elastan %6' -> list of {value, dictionary_value_id}"""
    if not material_str:
        return [{"value": "Хлопок", "dictionary_value_id": 62174}]

    results = []
    seen = set()
    # Split by comma and slash
    import re
    parts = re.split(r"[,/]", material_str)
    for part in parts:
        # Extract material name (remove percentage)
        name = re.sub(r"%\d+", "", part).strip().lower()
        if not name:
            continue
        mat_id  = MATERIAL_ID_MAP.get(name, 0)
        mat_ru  = MATERIAL_RU_MAP.get(name, name.capitalize())
        if mat_ru not in seen:
            seen.add(mat_ru)
            results.append({"value": mat_ru, "dictionary_value_id": mat_id})

    return results if results else [{"value": "Хлопок", "dictionary_value_id": 62174}]

COLOR_ID_MAP = {
    # Single word
    "Beyaz":          61571,
    "Optik":          61571,
    "Optik Beyaz":    61571,
    "Siyah":          61574,
    "Bej":            61573,
    "Ten":            61573,
    "Kahverengi":     61575,
    "Vizon":          61591,
    "Gri":            61576,
    "Sarı":           61578,
    "Kırmızı":        61579,
    "Pembe":          61580,
    "Mavi":           61581,
    "Yeşil":          61583,
    "Lacivert":       61592,
    "Mor":            61586,
    "Lila":           61588,
    "Turuncu":        61585,
    "Krem":           258411648,
    "Ekru":           61597,
    "Seramik":        61597,
    "Kırık":          61597,
    "Mint":           61589,
    "Bordo":          61590,
    "Fuşya":          61599,
    "Indigo":         61592,
    # Two word
    "Parlak Kırmızı": 61579,
    "Açık Pembe":     61596,
    "Açık Mavi":      61584,
    "Açık Yeşil":     61589,
    "Açık Lila":      61588,
    "Açık Bej":       61593,
    "Açık Gri":       61594,
    "Koyu Mavi":      61592,
    "Koyu Yeşil":     61602,
    "Koyu Gri":       61600,
    "Koyu Mor":       61586,
    "Koyu Pembe":     61611,
    "Koyu Kırmızı":   61590,
    "Koyu İndigo":    61592,
    "Pastel Pembe":   61596,
    "Pastel Mavi":    61584,
    "Pastel Sarı":    970673967,
    "Pastel Yeşil":   61589,
    "Parlak Sarı":    61578,
    "Parlak Mor":     61586,
    "Parlak Pembe":   61599,
    # Extra
    "Renkli":         369939085,
    "Gül":            61580,
    "Haki":           258411654,
    "Antrasit":       61600,
    "Buz":            61584,
    "Pudra":          61596,
    "Şampanya":       258411648,
    "Tarçın":         61575,
    "Leylak":         61588,
    "Turkuaz":        61595,
    "Gardenya":       61597,
    "Bronz":          61587,
    "İndigo":         61592,
    "Krema":          258411648,
    "Cream":          258411648,
    "Taş":            61594,
    "Saks":           61584,
    "Petrol":         61592,
    "Mercan":         61601,
    "Eflatun":        61588,
    "Gümüş":          61610,
    "Sedef":          61597,
    "Hardal":         258411664,
    "Kiremit":        61603,
    "Mürdüm":         61590,
    "Okyanus":        61581,
    "Duman":          61600,
    "Kestane":        61575,
    "Taba":           61573,
    "Buğday":         61573,
    "Jade":           61583,
    "Nude":           61573,
    "Marshmallow":    61571,
    "Açık Kahverengi":61591,
    "Açık Ten":       61573,
    "Açık Gül":       61596,
    "Açık Sarı":      970673967,
    "Açık Turuncu":   61585,
    "Açık Mint":      61589,
    "Açık Kahve":     61591,
    "Koyu Bej":       61604,
    "Koyu Lila":      61586,
    "Koyu Indigo":    61592,
    "Pastel Bej":     61593,
    "Pastel Renkli":  369939085,
    "Parlak Vizon":   61591,
    "Parlak File":    61574,
    "Pink":           61580,
    "Red":            61579,
    "Blue":           61581,
    "Rose":           61580,
    "Violet":         61586,
    "Silver":         61610,
    "Golden":         61582,
    "Lime":           61589,
    "Neon":           369939085,
    "Sorbet":         61596,
    "Midnight":       61592,
    "Orkide":         61586,
    "Cappuccino":     61575,
    "Latte":          61591,
}

# S/M/L/XL -> Russian size conversion
SIZE_CONVERSION = {
    "XS":  {"value": "42", "id": 35427} if False else {"value": "42", "id": 0},
    "S":   {"value": "44", "id": 35428},
    "M":   {"value": "46", "id": 35429},
    "L":   {"value": "48", "id": 35430},
    "XL":  {"value": "50", "id": 35431},
    "XXL": {"value": "52", "id": 35432},
    "2XL": {"value": "52", "id": 35432},
    "3XL": {"value": "54", "id": 35433},
}

# Sütyen beden IDs
BRA_SIZE_ID_MAP = {
    "75A": 35600, "75B": 35602, "75C": 35603, "75D": 35605,
    "80A": 35612, "80B": 35613, "80C": 35614, "80D": 35616,
    "85B": 35622, "85C": 35624, "85D": 35626,
    "90B": 35632, "90C": 35633, "90D": 35634,
}


def convert_size(size: str) -> dict:
    """Convert size to Ozon dictionary value."""
    if size in SIZE_CONVERSION:
        return SIZE_CONVERSION[size]
    if size in BRA_SIZE_ID_MAP:
        return {"value": size, "id": BRA_SIZE_ID_MAP[size]}
    return {"value": size, "id": 0}


def build_payload(product):
    code     = product["product_code"]
    name_ru  = product.get("name_ru") or product.get("name", "")
    desc_ru  = product.get("description_ru") or product.get("description", "")
    color_tr = product.get("color", "")
    color_ru = get_color_ru(color_tr)
    color_id = COLOR_ID_MAP.get(color_tr, COLOR_ID_MAP.get("Renkli", 369939085))
    price    = calculate_price(product.get("sale_price", 0))
    images   = product.get("images", [])
    variants = product.get("variants", [])
    material = product.get("material", "")
    # Fallback: extract material from TR description badges
    if not material:
        desc_tr = product.get("description", "")
        if "pamuklu" in desc_tr.lower() or "pamuk" in desc_tr.lower():
            material = "Pamuk %100"
        elif "viskoz" in desc_tr.lower():
            material = "Viskoz %100"
        elif "poliamid" in desc_tr.lower() or "poliami̇d" in desc_tr.lower():
            material = "Poliamid %100"
    prefix   = code.rsplit("-", 1)[0]
    materials = parse_materials(material)

    # Build size values with dictionary IDs
    sizes = []
    for v in variants:
        if v.get("in_stock"):
            s = convert_size(v["size"])
            sizes.append({"value": s["value"], "dictionary_value_id": s["id"]})

    return {
        "name":                    name_ru,
        "offer_id":                code,
        "barcode":                 "",
        "description_category_id": 200001517,
        "type_id":                 93065,
        "price":                   str(price),
        "old_price":               str(price),
        "currency_code":           "USD",
        "vat":                     "0",
        "weight":                  150,
        "weight_unit":             "g",
        "dimension_unit":          "mm",
        "height":                  50,
        "depth":                   200,
        "width":                   300,
        "images":                  images[:10],
        "description":             desc_ru[:4000] if desc_ru else name_ru,
        "attributes": [
            {"id": 31,    "complex_id": 0, "values": [{"value": "Penti",       "dictionary_value_id": 0}]},
            {"id": 4191,  "complex_id": 0, "values": [{"value": desc_ru[:4000] if desc_ru else name_ru, "dictionary_value_id": 0}]},
            {"id": 10096, "complex_id": 0, "values": [{"value": color_ru,      "dictionary_value_id": color_id}]},
            {"id": 9163,  "complex_id": 0, "values": [{"value": "Женский",     "dictionary_value_id": 0}]},
            {"id": 8229,  "complex_id": 0, "values": [{"value": "Бюстгальтер", "dictionary_value_id": 0}]},
            {"id": 8292,  "complex_id": 0, "values": [{"value": prefix,        "dictionary_value_id": 0}]},
            {"id": 4295,  "complex_id": 0, "values": sizes},
            {"id": 4496,  "complex_id": 0, "values": materials},
        ],
    }


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--group",  "-g", default="women_bra", help="Group to upload")
    ap.add_argument("--limit",  "-l", type=int, default=232, help="Max products to upload")
    ap.add_argument("--offset", "-o", type=int, default=0,   help="Start from offset")
    args = ap.parse_args()

    base_url  = "https://api-seller.ozon.ru"
    fpath     = Path(__file__).parent.parent / f"data/penti/translated/{args.group}.json"
    rejected  = Path(__file__).parent.parent / "data/penti/rejected.json"
    uploaded  = Path(__file__).parent.parent / "data/penti/uploaded.json"

    products = json.loads(fpath.read_text(encoding="utf-8"))
    products = products[args.offset : args.offset + args.limit]

    print(f"Group: {args.group} | Total: {len(products)} products | Offset: {args.offset}")
    print()

    # Build payloads in batches of 100
    batch_size   = 100
    all_rejected = json.loads(rejected.read_text()) if rejected.exists() else []
    all_uploaded = json.loads(uploaded.read_text()) if uploaded.exists() else []

    total_ok  = 0
    total_err = 0

    for i in range(0, len(products), batch_size):
        batch = products[i : i + batch_size]
        items = [build_payload(p) for p in batch]

        print(f"Batch {i//batch_size + 1}: sending {len(items)} products...")
        resp = requests.post(
            f"{base_url}/v3/product/import",
            headers=HEADERS,
            json={"items": items},
        )

        if resp.status_code != 200:
            print(f"  ERROR: {resp.status_code} {resp.text[:200]}")
            continue

        task_id = resp.json().get("result", {}).get("task_id")
        if not task_id:
            print(f"  No task_id in response")
            continue

        print(f"  Task ID: {task_id} -- waiting 15s...")
        time.sleep(15)

        status_resp = requests.post(
            f"{base_url}/v1/product/import/info",
            headers=HEADERS,
            json={"task_id": task_id},
        )
        status_data = status_resp.json().get("result", {})
        items_status = status_data.get("items", [])

        batch_ok  = 0
        batch_err = 0
        for item in items_status:
            errors = item.get("errors", [])
            real_errors = [e for e in errors if e.get("level") == "error"]
            if item["status"] == "imported" and not real_errors:
                all_uploaded.append({
                    "offer_id":   item["offer_id"],
                    "product_id": item["product_id"],
                    "group":      args.group,
                })
                batch_ok += 1
            else:
                all_rejected.append({
                    "offer_id": item["offer_id"],
                    "status":   item["status"],
                    "errors":   errors,
                    "group":    args.group,
                })
                batch_err += 1

        print(f"  OK: {batch_ok} | Errors: {batch_err}")
        total_ok  += batch_ok
        total_err += batch_err

        # Save after each batch
        rejected.write_text(json.dumps(all_rejected, ensure_ascii=False, indent=2))
        uploaded.write_text(json.dumps(all_uploaded, ensure_ascii=False, indent=2))

        time.sleep(2)

    print(f"\nDone -- Uploaded: {total_ok} | Rejected: {total_err}")
    print(f"  Uploaded log: {uploaded}")
    print(f"  Rejected log: {rejected}")


if __name__ == "__main__":
    main()
