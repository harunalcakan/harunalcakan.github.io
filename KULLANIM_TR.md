# Portfolyo v2 — Kullanım
## İlk kurulum (WSL)
ZIP'i açıp içindeki `portfolio-v2` dizinine geç. Şimdilik Git'e dokunmadan:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python tools/editor.py
```

Windows masaüstüne kopyalanan `Portfolio_Yonetim.cmd` dosyasına çift tıklayarak paneli açabilirsin. Alternatif olarak tarayıcıdan http://127.0.0.1:8765/ adresini aç. Port doluysa `python tools/editor.py --port 8766` kullan. WSL'de Python venv eksikse `sudo apt install python3-venv` gerekebilir.

- **Yönetim:** Bilgileri değiştir, makale/proje ekle, yazılım durumlarını güncelle, fotoğraf ya da resmî CV yükle.
- **Kaydet:** Siteyi ve otomatik CV'yi yeniden oluşturur. Önceki içerik ve medya `.local-backups/` altında saklanır.
- **Önizleme:** Sağ üstteki butonla değişikliklerin yerel görünümünü aç.
- **Yayınlama:** **Kaydet ve yayımla** düğmesi verileri kaydeder, GitHub'a gönderir ve GitHub Actions üzerinden dağıtımı başlatır. Normal güncellemelerde terminal, commit ve push gerekmez. Scholar otomatik güncellemeleri de eşitlenir. Çakışma durumunda yereldeki kayıtlar korunur. Canlı site ancak GitHub Actions tamamlandığında güncellenir.

## Neler değişti?
- İngilizce varsayılan, Türkçe ayrı URL ile; iki dilde sayfalar doğrudan HTML olarak üretiliyor.
- Fotoğraf henüz yoksa HN baş harfleri görünür.
- 4 makale, 16 konferans kaydı, eğitim/öğretim/tez ve 2 proje korunmuştur. Yeni veya kabul edilmemiş yayın eklenmemiştir.
- COLLUM ve GMXKit **geliştirme aşamasında**; indirme veya yayımlanma iddiası yoktur.
- Tarih bilgisiyle Scholar atıf ve h-index değerleri ana sayfada ve yayınlar sayfasında gösterilir. Makale bazında eski kayıtlı atıf sayıları canlı metrik değildir.
- CV'ler kayıtlardan otomatik ve metin tabanlı oluşturulur. Başvuru öncesinde kişisel kontrol ve gerekirse resmî CV yükleme önerilir.
- Sadece `public/` yayınlanır. Yönetim aracı ve ham içerik deposunda kalır. Yayımlanan HTML/CSS/JS ve yüklenen medya herkese açıktır.
- Dış CDN, ziyaretçi sayacı ve gerçek zamanlı atıf çağrıları kaldırılmıştır.
- Eski URL'ler, okuma notları bölümü, tez ayrıntıları, dijital fikirler, donanım ve mevcut sosyal paylaşım kartı korunmuştur.

## Testler
```bash
python -m unittest discover -s tests -v
```

Gerçek tarayıcıda otomatik mobil ve masaüstü kontrolü (isteğe bağlı, ilk kurulum internet gerektirir):
```bash
pip install playwright
playwright install chromium
python tools/browser_check.py
```
Bu komut 320/390/768/1024/1440 piksel genişliklerde EN/TR, tema, menü ve yatay taşma kontrollerini yürütür ve yerel ekran görüntüleri oluşturur.

## İçerik kurtarma yaması — ilk uygulama
Bu ZIP, mevcut `content/site.json`, `media/`, `assets/style.css` ve `assets/site.js` dosyalarının üzerine yazmaz.
`python tools/restore_legacy.py` eski eksik kayıtları bir defaya mahsus ekler ve önceki JSON'u `.local-backups/` içinde saklar.
Önceden yapılan yerel düzenlemeler korunur; tekrar çalıştırmak sonradan yaptığınız silmeleri geri getirmez.
Canlı siteye göndermeden önce önizleme kontrolü yapın.
