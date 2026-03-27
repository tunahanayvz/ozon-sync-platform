import json
import re

def extract_all_words(json_files):
    """Tüm benzersiz kelimeleri çıkar (marka adları hariç)"""
    
    all_words = set()
    brands = set()
    
    for json_file in json_files:
        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                products = json.load(f)
            
            for product in products:
                # Marka adını al (ilk satır, büyük harf)
                name = product.get('name', '')
                lines = name.split('\n')
                if lines:
                    brand = lines[0].strip().upper()
                    brands.add(brand)
                
                # Tüm metinleri topla
                texts = [
                    product.get('name', ''),
                    product.get('color', ''),
                    product.get('size_mm', ''),
                    product.get('quantity', ''),
                    product.get('material', ''),
                    product.get('description', ''),
                    product.get('product_info', ''),
                    product.get('care_instructions', '')
                ]
                
                for text in texts:
                    if text:
                        # Kelimeleri ayır (Türkçe karakterler)
                        words = re.findall(r'[a-züğışöçâ]+', text.lower())
                        all_words.update(words)
        
        except FileNotFoundError:
            print(f"⚠️  {json_file} bulunamadı, atlanıyor...")
    
    # Marka adlarını ve kısa kelimeleri filtrele
    brands_lower = {b.lower() for b in brands}
    
    filtered_words = sorted([
        word for word in all_words 
        if len(word) >= 2 
        and not word.isdigit() 
        and word not in brands_lower
        and word not in ['cm', 'mm', 'kg', 'gr', 'adet', 'li', 'lu', 'lı', 'lü']
    ])
    
    return filtered_words, brands

def save_for_translation(words):
    """Çeviri için hazırla"""
    
    print("=" * 70)
    print(f"TOPLAM {len(words)} BENZERSİZ KELİME BULUNDU")
    print("=" * 70)
    print()
    
    # JSON'a kaydet
    word_dict = {word: "" for word in words}
    
    with open('kelime_listesi.json', 'w', encoding='utf-8') as f:
        json.dump(word_dict, f, ensure_ascii=False, indent=2)
    
    print("✅ kelime_listesi.json kaydedildi")
    print()
    
    # İlk 50 kelimeyi göster
    print("İLK 50 KELİME:")
    print("-" * 70)
    for i, word in enumerate(words[:50], 1):
        print(f"{i:3}. {word}")
    
    print()
    print("=" * 70)
    print("ŞİMDİ NE YAPMALIYIZ?")
    print("=" * 70)
    print("1. kelime_listesi.json dosyasını ChatGPT'ye yükle")
    print("2. 'Bu kelimeleri Türkçe→Rusça çevir, JSON formatında dön' de")
    print("3. Dönen JSON'u tr_ru_sozluk.json olarak kaydet")
    print("=" * 70)

if __name__ == "__main__":
    json_files = [
        'ikea_aydinlatma_20260220_134935.json'
    ]
    
    print("Kelimeler çıkarılıyor...\n")
    
    words, brands = extract_all_words(json_files)
    
    print(f"Marka adları (korunacak): {len(brands)} adet")
    print(", ".join(sorted(brands)[:10]))
    print()
    
    save_for_translation(words)
