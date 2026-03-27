import json
import time
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager

class IkeaStokKontrol:
    def __init__(self):
        print("Browser baslatiliyor...")
        chrome_options = Options()
        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=chrome_options)
        self.driver.maximize_window()
        print("Browser hazir!\n")
        
        self.hedef_magazalar = [
            "IKEA Kartal",
            "IKEA Ümraniye",
            "IKEA Bayrampaşa",
            "İnternet Mağazası"
        ]
    
    def close_cookie(self):
        time.sleep(2)
        try:
            buttons = self.driver.find_elements(By.TAG_NAME, 'button')
            for btn in buttons:
                text = btn.text.lower()
                if 'kabul' in text:
                    btn.click()
                    print("Cerez kabul edildi")
                    time.sleep(1)
                    break
        except:
            pass
    
    def get_stok_durumu(self, url, first_visit=False):
        print(f"Stok kontrol ediliyor: {url}")
        
        if first_visit:
            self.driver.get(url)
            time.sleep(3)
            self.close_cookie()
        else:
            self.driver.get(url)
            time.sleep(3)
        
        stok_bilgileri = {}
        
        for magaza in self.hedef_magazalar:
            stok_bilgileri[magaza] = "Bilgi Yok"
        
        try:
            stok_button = self.driver.find_element(By.XPATH, "//a[contains(text(), 'Mağaza stok durumunu kontrol et')]")
            stok_button.click()
            print("  Stok butonu tiklandi, bekleniyor...")
            time.sleep(5)
            
            page_text = self.driver.find_element(By.TAG_NAME, 'body').text
            lines = page_text.split('\n')
            
            for i, line in enumerate(lines):
                line_clean = line.strip()
                
                if line_clean in self.hedef_magazalar:
                    if i + 1 < len(lines):
                        next_line = lines[i + 1].strip()
                        
                        if next_line and next_line not in self.hedef_magazalar:
                            stok_bilgileri[line_clean] = next_line
                            print(f"  {line_clean}: {next_line}")
        
        except Exception as e:
            print(f"  HATA: Stok bilgisi alinamadi - {e}")
        
        print()
        return stok_bilgileri
    
    def kontrol_et(self, json_dosya, test_limit=5):
        print("="*60)
        print("IKEA STOK KONTROL BASLADI")
        print("="*60 + "\n")
        
        try:
            with open(json_dosya, 'r', encoding='utf-8') as f:
                urunler = json.load(f)
        except Exception as e:
            print(f"HATA: JSON dosyasi okunamadi - {e}")
            self.driver.quit()
            return
        
        print(f"Toplam {len(urunler)} urun bulundu.")
        print(f"Ilk {test_limit} urun kontrol edilecek.\n")
        
        test_urunler = urunler[:test_limit]
        
        for i, urun in enumerate(test_urunler, 1):
            print(f"[{i}/{len(test_urunler)}] Kontrol ediliyor...")
            
            stok = self.get_stok_durumu(urun['url'], first_visit=(i==1))
            urun['stok'] = stok
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = json_dosya.replace('.json', f'_STOK_{timestamp}.json')
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(test_urunler, f, ensure_ascii=False, indent=2)
        
        print("="*60)
        print("STOK KONTROL TAMAMLANDI!")
        print("="*60)
        print(f"Kontrol edilen: {len(test_urunler)} urun")
        print(f"Dosya: {output_file}")
        print("="*60 + "\n")
        
        self.driver.quit()

if __name__ == "__main__":
    json_dosya = input("JSON dosya adi girin (ornek: ikea_kulplar.json): ")
    
    kontrol = IkeaStokKontrol()
    kontrol.kontrol_et(json_dosya, test_limit=5)
