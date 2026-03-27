import requests
import json
import time
import re

CLIENT_ID = "2906694"
API_KEY = "b087b16d-7447-4ed6-b35b-5e6c9c08f99f"
BASE_URL = "https://api-seller.ozon.ru"

headers = {
    "Client-Id": CLIENT_ID,
    "Api-Key": API_KEY,
    "Content-Type": "application/json"
}

def load_dictionary():
    """Türkçe-Rusça sözlüğü yükle"""
    try:
        with open('tr_ru_sozluk.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    except:
        print("⚠️  tr_ru_sozluk.json bulunamadı, basit sözlük kullanılacak")
        return {}

TR_RU_DICT = load_dictionary()

PHRASES = {
    'masa lambası': 'настольная лампа',
    'yer lambası': 'напольная лампа',
    'tavan lambası': 'потолочная лампа',
    'led lambası': 'светодиодная лампа',
    'dekoratif aydınlatma': 'декоративное освещение',
    'paslanmaz çelik': 'нержавеющая сталь',
    'metal rengi': 'металлический цвет',
    'pilli led': 'светодиод на батарейках',
    'uzaktan kumanda': 'дистанционное управление',
    'ayarlanabilir parlaklık': 'регулируемая яркость',
}

def smart_translate(text):
    """Akıllı çeviri: Önce kelime grupları, sonra tek kelimeler"""
    
    if not text:
        return text
    
    lines = text.split('\n')
    if len(lines) > 1:
        brand = lines[0].strip()
        rest = ' '.join(lines[1:])
    else:
        brand = ""
        rest = text
    
    translated = rest.lower()
    
    for tr_phrase, ru_phrase in sorted(PHRASES.items(), key=lambda x: -len(x[0])):
        translated = translated.replace(tr_phrase, ru_phrase)
    
    words = re.findall(r'[a-züğışöçâ]+|[^a-züğışöçâ]+', translated)
    result = []
    
    for word in words:
        if re.match(r'[a-züğışöçâ]+', word):
            result.append(TR_RU_DICT.get(word, word))
        else:
            result.append(word)
    
    translated_text = ''.join(result)
    
    if brand:
        return f"{brand}\n{translated_text}"
    else:
        return translated_text

def calculate_price_usd(try_price, margin=1.0):
    """TRY → USD + Kar marjı"""
    try:
        try_clean = try_price.replace('₺', '').replace('\n', '').strip()
        try_clean = try_clean.replace('.', '').replace(',', '.')
        try_float = float(try_clean)
        usd_price = try_float / 34.0
        final_price = usd_price * (1 + margin)
        return round(final_price, 2)
    except:
        return 10.0

def upload_products(json_file, category_id=17028941, type_id=91637, batch_size=100):
    """Toplu ürün yükleme"""
    
    with open(json_file, 'r', encoding='utf-8') as f:
        ikea_products = json.load(f)
    
    print("=" * 70)
    print(f"TOPLU ÜRÜN YÜKLEME - OZON")
    print("=" * 70)
    print(f"Toplam ürün: {len(ikea_products)}")
    print(f"Sözlük: {len(TR_RU_DICT)} kelime")
    print(f"Kelime grupları: {len(PHRASES)} ifade")
    print()
    
    batches = [ikea_products[i:i + batch_size] for i in range(0, len(ikea_products), batch_size)]
    
    total_success = 0
    total_failed = 0
    
    for batch_num, batch in enumerate(batches, 1):
        print(f"\n📦 BATCH {batch_num}/{len(batches)} ({len(batch)} ürün)")
        print("-" * 70)
        
        ozon_items = []
        
        for product in batch:
            name = product['name'].replace('\n', ' ').strip()
            name_ru = smart_translate(name)
            price = calculate_price_usd(product['price'], margin=1.0) if product['price'] else 10.0
            
            if batch_num == 1 and len(ozon_items) < 3:
                print(f"\n   TR: {name[:60]}")
                print(f"   RU: {name_ru[:60]}")
            
            ozon_item = {
                "offer_id": product['sku'],
                "name": name_ru[:500],
                "price": str(price),
                "old_price": "0",
                "currency_code": "USD",
                "vat": "0",
                "description_category_id": category_id,
                "type_id": type_id,
                "barcode": "",
                "images": product['images'][:15],
                "depth": 100,
                "width": 100,
                "height": 200,
                "dimension_unit": "mm",
                "weight": 500,
                "weight_unit": "g",
                "attributes": [
                    {"id": 8229, "values": [{"dictionary_value_id": type_id, "value": "Masa lambası"}]},
                    {"id": 85, "values": [{"dictionary_value_id": 0, "value": "IKEA"}]},
                    {"id": 9048, "values": [{"value": name_ru[:500]}]}
                ]
            }
            
            ozon_items.append(ozon_item)
        
        payload = {"items": ozon_items}
        url = f"{BASE_URL}/v3/product/import"
        
        try:
            response = requests.post(url, headers=headers, json=payload)
            
            if response.status_code == 200:
                data = response.json()
                task_id = data['result']['task_id']
                print(f"\n✅ Task ID: {task_id}")
                
                time.sleep(5)
                success, failed = check_upload_status(task_id)
                
                total_success += success
                total_failed += failed
                
                print(f"   Başarılı: {success}, Hatalı: {failed}")
            else:
                print(f"❌ API Hatası: {response.text}")
                total_failed += len(batch)
        except Exception as e:
            print(f"❌ Hata: {e}")
            total_failed += len(batch)
        
        if batch_num < len(batches):
            time.sleep(10)
    
    print("\n" + "=" * 70)
    print("TAMAMLANDI!")
    print("=" * 70)
    print(f"✅ Başarılı: {total_success}")
    print(f"❌ Hatalı: {total_failed}")

def check_upload_status(task_id):
    """Durum kontrolü"""
    url = f"{BASE_URL}/v1/product/import/info"
    payload = {"task_id": task_id}
    
    for i in range(10):
        time.sleep(3)
        
        try:
            response = requests.post(url, headers=headers, json=payload)
            
            if response.status_code == 200:
                data = response.json()
                items = data['result']['items']
                
                success = sum(1 for item in items if item['status'] == 'imported')
                failed = sum(1 for item in items if item['status'] == 'failed')
                
                if success + failed == len(items):
                    return success, failed
        except:
            pass
    
    return 0, 0

if __name__ == "__main__":
    json_file = input("JSON dosyası: ")
    confirm = input("Devam? (evet/hayır): ")
    
    if confirm.lower() in ['evet', 'e']:
        upload_products(json_file)
    else:
        print("İptal.")

