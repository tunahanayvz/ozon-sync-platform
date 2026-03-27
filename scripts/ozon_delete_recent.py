import requests
import json
import time

CLIENT_ID = "2906694"
API_KEY = "b087b16d-7447-4ed6-b35b-5e6c9c08f99f"
BASE_URL = "https://api-seller.ozon.ru"

headers = {
    "Client-Id": CLIENT_ID,
    "Api-Key": API_KEY,
    "Content-Type": "application/json"
}

def get_products_by_json(json_file):
    """JSON'daki SKU'larla eşleşen ürünleri bul"""
    
    # İKEA JSON'unu oku
    with open(json_file, 'r', encoding='utf-8') as f:
        ikea_products = json.load(f)
    
    ikea_skus = set([p['sku'] for p in ikea_products])
    
    print(f"✅ JSON'dan {len(ikea_skus)} SKU okundu\n")
    
    # Ozon'dan ürünleri çek
    url = f"{BASE_URL}/v3/product/list"
    payload = {"filter": {}, "limit": 1000}
    
    try:
        response = requests.post(url, headers=headers, json=payload)
        
        if response.status_code == 200:
            data = response.json()
            all_items = data['result']['items']
            
            # SKU eşleşenleri filtrele
            matching_items = [
                item for item in all_items 
                if item['offer_id'] in ikea_skus
            ]
            
            print(f"✅ Ozon'da {len(matching_items)} eşleşen ürün bulundu\n")
            return matching_items
        else:
            print(f"❌ Hata: {response.text}")
            return []
            
    except Exception as e:
        print(f"❌ Hata: {e}")
        return []

def archive_products(product_ids):
    """Ürünleri arşivle"""
    url = f"{BASE_URL}/v1/product/archive"
    
    batches = [product_ids[i:i + 100] for i in range(0, len(product_ids), 100)]
    
    total_archived = 0
    
    for batch_num, batch in enumerate(batches, 1):
        print(f"\n📦 Batch {batch_num}/{len(batches)} ({len(batch)} ürün)")
        
        payload = {"product_id": batch}
        
        try:
            response = requests.post(url, headers=headers, json=payload)
            
            if response.status_code == 200:
                print(f"✅ {len(batch)} ürün silindi!")
                total_archived += len(batch)
            else:
                print(f"❌ Hata: {response.text}")
                
        except Exception as e:
            print(f"❌ Hata: {e}")
        
        time.sleep(2)
    
    return total_archived

if __name__ == "__main__":
    print("=" * 70)
    print("SADECE SON YÜKLENENLERİ SİL")
    print("=" * 70)
    print()
    
    json_file = input("JSON dosyası (örn: ikea_aydinlatma_20260220_134935.json): ")
    
    # Eşleşenleri bul
    products = get_products_by_json(json_file)
    
    if not products:
        print("Eşleşen ürün bulunamadı!")
        exit()
    
    # İlk 10'u göster
    print("SİLİNECEK ÜRÜNLER (İlk 10):")
    print("-" * 70)
    for i, p in enumerate(products[:10], 1):
        print(f"{i}. {p['offer_id']} - {p.get('name', 'İsimsiz')}")
    print()
    
    print(f"⚠️  TOPLAM {len(products)} ÜRÜN SİLİNECEK!")
    print()
    
    confirm = input("Devam etmek istiyor musun? (EVET yazman gerekiyor): ")
    
    if confirm == "EVET":
        product_ids = [p['product_id'] for p in products]
        archived = archive_products(product_ids)
        
        print("\n" + "=" * 70)
        print("SİLME TAMAMLANDI!")
        print("=" * 70)
        print(f"✅ {archived} ürün silindi")
    else:
        print("İptal edildi.")
