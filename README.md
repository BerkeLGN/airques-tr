# AirQues TR - Hava Kalitesi Tahmin Platformu
Türkiye'nin 81 ili için **Open-Meteo** verilerini kullanarak ertesi günün hava kalitesini (**PM2.5**, **PM10**, **NO₂** ve **European AQI**) tahmin eden, **FastAPI** ve **Leaflet.js** tabanlı web servisi uygulaması.

## Özellikler
- **Etkileşimli Türkiye Haritası:** API anahtarı gerektirmeyen OpenStreetMap katmanı üzerinde `maxBounds` ile Türkiye odaklı görünüm ve öne çıkan iller için renk kodlu AQI pinleri.
- **Hızlı İl Arama ve Detay Kartı:** 81 il arasında Türkçe karakter uyumlu anlık arama; seçim sonrası `/static/bg/<slug>.png` görseli, ertesi gün kirletici tahminleri, sağlık önerisi ve güncel hava durumu.
- **İki Katmanlı Önbellek (Cache):** İstemci tarafında bellek içi önbellek ve sunucu tarafında (*in-memory*) önbellekleme ile düşük gecikme ve azaltılmış dış API çağrısı.
- **JWT Korumalı Yönetim Paneli (`/admin`):** Güvenli giriş (şifre göster/gizle desteği), anlık KPI'lar (kayıtlı il, toplam tahmin, önbellek isabet oranı), en çok sorgulanan 5 il, model performans özeti ve son 10 tahmin kaydı.
- **Kalıcı Kayıt (SQLite):** Tahmin isteklerinin ve önbellek durumlarının `data/aircast.db` üzerinde loglanması.

## Kullanılan Teknolojiler
- **Backend:** Python, FastAPI, Uvicorn, JWT Kimlik Doğrulama
- **Veri & Önbellek:** SQLite (`data/aircast.db`), Sunucu Belleği (*in-memory cache*), Open-Meteo API
- **Frontend:** HTML5, CSS3, Vanilla JavaScript, Leaflet.js, OpenStreetMap
- **Makine Öğrenmesi:** LightGBM, Scikit-learn, Pandas
- **Dağıtım:** Docker & Docker Compose

## Kurulum ve Yerel Çalıştırma

### 1. Depoyu Klonlayın
```bash
git clone https://github.com/BerkeLGN/airques-tr.git
cd airques-tr
```

### 2. Sanal Ortam Oluşturun ve Bağımlılıkları Yükleyin
```bash
python -m venv venv
```

Sanal ortamı aktifleştirin:
- **Windows:**
  ```bash
  venv\Scripts\activate
  ```
- **Linux / macOS:**
  ```bash
  source venv/bin/activate
  ```

Ardından paketleri yükleyin:
```bash
pip install -r requirements.txt
```

### 3. Ortam Değişkenlerini Ayarlayın
`.env.example` dosyasını `.env` olarak kopyalayıp kendi bilgilerinizi girin:
```bash
cp .env.example .env
```

```env
ADMIN_USERNAME=kullanici_adiniz
ADMIN_PASSWORD=guclu_sifreniz
JWT_SECRET_KEY=uzun_rastgele_gizli_anahtar
```

### 4. Uygulamayı Başlatın
```bash
uvicorn app.main:app --reload --workers 1
```
## Docker ile Çalıştırma
Container'ı derleyip başlatın:
```bash
docker compose up --build
```
Uygulama ayağa kalktığında ana haritaya ve yönetim paneline erişebilirsiniz. Durdurmak için:
```bash
docker compose down
```
**Dipnot:** Öncesinde depoyu klonlayıp .env.example dosyasını .env olarak kopyaladığınızdan emin olun.
- **Ana Harita:** `http://127.0.0.1:8000`
- **Yönetim Paneli:** `http://127.0.0.1:8000/admin`


