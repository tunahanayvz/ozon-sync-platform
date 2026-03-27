import requests
import json
import xml.etree.ElementTree as ET

def kategorileri_kaydet():
    """Sitemap'ten kategorileri çek ve kaydet"""
    print("Kategoriler sitemap'ten çekiliyor...")
    
    sitemap_url = "https://www.ikea.com.tr/sitemap/kategori.sitemap.xml"
    
    try:
        response = requests.get(sitemap_url)
        root = ET.fromstring(response.content)
        
        kategoriler = {}
        
        for url_elem in root.findall('.//{http://www.sitemaps.org/schemas/sitemap/0.9}url'):
            loc = url_elem.find('{http://www.sitemaps.org/schemas/sitemap/0.9}loc')
            if loc is not None:
                url = loc.text
                kategori_adi = url.split('/kategori/')[-1]
                kategoriler[kategori_adi] = url
        
        # JSON'a kaydet
        with open('ikea_kategoriler.json', 'w', encoding='utf-8') as f:
            json.dump(kategoriler, f, ensure_ascii=False, indent=2)
        
        print(f"✅ {len(kategoriler)} kategori kaydedildi: ikea_kategoriler.json\n")
        
        # Lamba/Aydınlatma kategorilerini göster
        print("AYDINLATMA/LAMBA KATEGORİLERİ:")
        print("-" * 60)
        for k in sorted(kategoriler.keys()):
            if 'lamba' in k.lower() or 'aydin' in k.lower() or 'isik' in k.lower():
                print(f"  {k}")
        
        return kategoriler
        
    except Exception as e:
        print(f"❌ Hata: {e}")
        return {}

if __name__ == "__main__":
    kategoriler = kategorileri_kaydet()
