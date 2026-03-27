import time
import json
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager

class IkeaScraperV2:
    def __init__(self):
        print("Browser başlatılıyor...")
        chrome_options = Options()
        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=chrome_options)
        self.driver.maximize_window()
        print("Browser hazır!\n")
        
        self.kategoriler = {}
        self.load_kategoriler()
    
    def load_kategoriler(self):
        """JSON dosyasından kategorileri yükle"""
        print("Kategoriler yükleniyor...")
        
        try:
            with open('ikea_kategoriler.json', 'r', encoding='utf-8') as f:
                self.kategoriler = json.load(f)
            
            print(f"✅ {len(self.kategoriler)} kategori yüklendi (ikea_kategoriler.json)\n")
        except FileNotFoundError:
            print("❌ ikea_kategoriler.json bulunamadı!")
            print("Önce 'python3 ikea_kategori_kaydet.py' çalıştırın\n")
            self.kategoriler = {}
        except Exception as e:
            print(f"❌ Kategori yükleme hatası: {e}\n")
            self.kategoriler = {}
    
    def close_cookie(self):
        """Çerez popup'ını kapat"""
        try:
            time.sleep(3)
            buttons = self.driver.find_elements(By.TAG_NAME, 'button')
            for btn in buttons:
                try:
                    text = btn.text.lower()
                    if 'kabul' in text or 'accept' in text:
                        btn.click()
                        time.sleep(2)
                        return
                except:
                    pass
        except:
            pass
    
    def extract_from_name(self, name):
        """İsimden bilgi çıkar"""
        info = {
            "color": "",
            "size_mm": "",
            "quantity": ""
        }
        
        parts = name.split(',')
        for part in parts:
            part = part.strip()
            # Renk
            if 'beyaz' in part.lower() or 'siyah' in part.lower() or 'metal' in part.lower() or 'pirinç' in part.lower() or 'deri' in part.lower():
                info['color'] = part
            # Boyut
            if 'mm' in part.lower() or 'cm' in part.lower():
                info['size_mm'] = part
            # Miktar
            if 'adet' in part.lower():
                info['quantity'] = part
        
        return info
    
    def extract_product_details(self, url):
        """Ürün detaylarını çek"""
        try:
            self.driver.get(url)
            time.sleep(4)
            
            product_data = {
                "url": url,
                "sku": "",
                "name": "",
                "price": "",
                "description": "",
                "images": [],
                "assembly_pdf": "",
                "color": "",
                "size_mm": "",
                "quantity": "",
                "material": "",
                "care_instructions": "",
                "product_info": "",
                "country_of_origin": "",
                "package": {
                    "width_cm": 0,
                    "height_cm": 0,
                    "length_cm": 0,
                    "weight_kg": 0
                }
            }
            
            # SKU
            try:
                sku_elem = self.driver.find_element(By.CLASS_NAME, 'product-code')
                product_data['sku'] = sku_elem.text.strip()
            except:
                pass
            
            # İsim
            try:
                name_elem = self.driver.find_element(By.TAG_NAME, 'h1')
                product_data['name'] = name_elem.text.strip()
                
                # İsimden bilgi çıkar
                name_info = self.extract_from_name(product_data['name'])
                if not product_data['color']:
                    product_data['color'] = name_info['color']
                if not product_data['size_mm']:
                    product_data['size_mm'] = name_info['size_mm']
                if not product_data['quantity']:
                    product_data['quantity'] = name_info['quantity']
            except:
                pass
            
            # FİYAT
            try:
                price_elem = self.driver.find_element(By.CSS_SELECTOR, 'span.price')
                product_data['price'] = price_elem.text.strip()
            except:
                pass
            
            # Görseller
            try:
                img_elems = self.driver.find_elements(By.CSS_SELECTOR, 'img[src*="image-ikea"]')
                seen_urls = set()
                for img in img_elems:
                    src = img.get_attribute('src')
                    if src and 'image-ikea.mncdn.com' in src and src not in seen_urls:
                        clean_src = src.replace('190_190', '500_500').replace('110_110', '500_500')
                        if '500_500' in clean_src:
                            product_data['images'].append(clean_src)
                            seen_urls.add(clean_src)
                            if len(product_data['images']) >= 10:
                                break
            except:
                pass
            
            # PDF
            try:
                pdf_link = self.driver.find_element(By.CSS_SELECTOR, 'a[href*="montaj-kilavuzu"]')
                product_data['assembly_pdf'] = pdf_link.get_attribute('href')
            except:
                pass
            
            # AÇIKLAMA
            try:
                page_text = self.driver.find_element(By.TAG_NAME, 'body').text
                lines = page_text.split('\n')
                desc_lines = []
                for line in lines:
                    if len(line) > 50 and any(keyword in line.lower() for keyword in ['lamba', 'aydınlatma', 'ışık', 'kulp', 'tutamaç', 'minimalist', 'modern']):
                        desc_lines.append(line.strip())
                        if len(desc_lines) >= 2:
                            break
                product_data['description'] = ' '.join(desc_lines)
            except:
                pass
            
            # MALZEME
            try:
                page_text = self.driver.find_element(By.TAG_NAME, 'body').text
                if 'Alüminyum' in page_text:
                    product_data['material'] = "Alüminyum, Toz kaplama"
                elif 'Pirinç' in page_text or 'pirinç' in page_text:
                    product_data['material'] = "Pirinç"
                elif 'Paslanmaz çelik' in page_text or 'paslanmaz' in page_text.lower():
                    product_data['material'] = "Paslanmaz çelik"
                elif 'Deri' in page_text or 'deri' in page_text:
                    product_data['material'] = "Deri"
                elif 'Çelik' in page_text:
                    product_data['material'] = "Çelik"
                elif 'Cam' in page_text or 'cam' in page_text:
                    product_data['material'] = "Cam"
                elif 'Plastik' in page_text or 'plastik' in page_text:
                    product_data['material'] = "Plastik"
            except:
                pass
            
            # EBATLAR
            try:
                page_text = self.driver.find_element(By.TAG_NAME, 'body').text
                lines = page_text.split('\n')
                
                for line in lines:
                    if 'Uzunluk:' in line and ('mm' in line or 'cm' in line) and not product_data['size_mm']:
                        product_data['size_mm'] = line.split('Uzunluk:')[1].strip()
                    elif 'Paket miktarı:' in line and not product_data['quantity']:
                        product_data['quantity'] = line.split('Paket miktarı:')[1].strip()
            except:
                pass
            
            # PAKET ÖLÇÜLERİ
            try:
                page_text = self.driver.find_element(By.TAG_NAME, 'body').text
                lines = page_text.split('\n')
                
                in_package_section = False
                
                for i, line in enumerate(lines):
                    if 'Paket Ölçüleri' in line or 'Paket No:' in line:
                        in_package_section = True
                        continue
                    
                    if in_package_section and ('Mağaza Stok' in line or 'Taksit' in line or 'Teknik Bilgiler' in line):
                        break
                    
                    if in_package_section:
                        try:
                            if line.startswith('Genişlik:') and 'cm' in line:
                                val = line.split(':')[1].replace('cm', '').strip()
                                product_data['package']['width_cm'] = float(val)
                            elif line.startswith('Yükseklik:') and 'cm' in line:
                                val = line.split(':')[1].replace('cm', '').strip()
                                product_data['package']['height_cm'] = float(val)
                            elif line.startswith('Uzunluk:') and 'cm' in line:
                                val = line.split(':')[1].replace('cm', '').strip()
                                product_data['package']['length_cm'] = float(val)
                            elif line.startswith('Ağırlık:') and 'kg' in line:
                                val = line.split(':')[1].replace('kg', '').strip()
                                product_data['package']['weight_kg'] = float(val)
                        except:
                            pass
            except:
                pass
            
            # ÜRETİM YERİ
            try:
                page_text = self.driver.find_element(By.TAG_NAME, 'body').text
                if 'Üretim Yeri:' in page_text:
                    lines = page_text.split('\n')
                    for line in lines:
                        if 'Üretim Yeri:' in line:
                            product_data['country_of_origin'] = line.split('Üretim Yeri:')[1].strip()
                            break
            except:
                pass
            
            return product_data
            
        except Exception as e:
            print(f"❌ Ürün detay hatası: {e}")
            return None
    
    def scrape(self, kategori_adi, max_products=10):
        """Kategoriyi tara"""
        if kategori_adi not in self.kategoriler:
            print(f"❌ '{kategori_adi}' kategorisi bulunamadı!")
            print("\nMevcut kategoriler (ilk 10):")
            for k in list(self.kategoriler.keys())[:10]:
                print(f"  - {k}")
            return []
        
        kategori_url = self.kategoriler[kategori_adi]
        print(f"Kategori: {kategori_adi}")
        print(f"URL: {kategori_url}\n")
        
        self.driver.get(kategori_url)
        time.sleep(5)
        self.close_cookie()
        
        # Scroll
        print("Sayfa yükleniyor...")
        for i in range(20):
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(5)
            print(f"  Scroll {i+1}/20")
        
        print("\nÜrün linkleri toplanıyor...")
        
        # Ürün linklerini topla
        product_links = []
        try:
            link_elems = self.driver.find_elements(By.CSS_SELECTOR, 'a[href*="/urun/"]')
            seen_urls = set()
            
            for elem in link_elems:
                href = elem.get_attribute('href')
                if href and href not in seen_urls:
                    product_links.append(href)
                    seen_urls.add(href)
                    if len(product_links) >= max_products:
                        break
        except Exception as e:
            print(f"❌ Link toplama hatası: {e}")
        
        print(f"✅ {len(product_links)} ürün bulundu\n")
        
        # Her ürünü tara
        products = []
        for i, link in enumerate(product_links, 1):
            print(f"[{i}/{len(product_links)}] Taranıyor...")
            product_data = self.extract_product_details(link)
            
            if product_data:
                products.append(product_data)
                print(f"  ✅ {product_data['sku']} - {product_data['price']} - {product_data['name'][:40]}...")
        
        return products
    
    def save_to_json(self, products, kategori_adi):
        """JSON'a kaydet"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"ikea_{kategori_adi}_{timestamp}.json"
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(products, f, ensure_ascii=False, indent=2)
        
        print(f"\n✅ {len(products)} ürün kaydedildi: {filename}")
        return filename
    
    def close(self):
        """Browser'ı kapat"""
        self.driver.quit()

if __name__ == "__main__":
    scraper = IkeaScraperV2()
    
    kategori = input("Kategori adı (örn: aydinlatma): ")
    max_products = int(input("Kaç ürün? (örn: 10): "))
    
    products = scraper.scrape(kategori, max_products)
    
    if products:
        scraper.save_to_json(products, kategori)
    
    scraper.close()
