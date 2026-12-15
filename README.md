# RecycleVision AI — Çevrim İçi Akademik Demo

Yapay zekâ ve bilgisayarlı görü tabanlı akıllı atık tespit ve analiz sistemi.
Atatürk Üniversitesi, Zeki Sistemlere Giriş dersi kapsamında hazırlanan
akademik projenin **çevrim içi demo sürümüdür**.

Uygulama, yüklenen görüntülerde `plastic`, `metal`, `glass` ve
`paper_cardboard` sınıflarını arar. Sonuçlar SQLite üzerinde saklanır ve
arayüzde gösterilir.

## Neler var?

- YOLO26n V2 ve YOLO26n V2.1 gerçek CPU çıkarımı.
- SSDLite320 MobileNetV3 Large gerçek CPU çıkarımı.
- Aynı görüntü ve güven eşiğinde iki modeli yan yana karşılaştırma.
- SQLite tabanlı görüntü, çıkarım ve tespit kaydı.
- 2.500 görüntülük dondurulmuş dış geliştirme benchmarkında ölçülmüş
  bilimsel karşılaştırma tabloları.
- Türkçe proje, veri kaynağı, lisans ve demo sınırları belgeleri.

## Neler yok?

- Üretim veritabanı (58.655 görüntü, yaklaşık 4,42 GiB) yüklenmemiştir.
- Üçüncü taraf veri kümesi görselleri telif/gizlilik nedeniyle paket dışıdır.
- Kullanıcı yüklemeleri ve kişisel dosya adları seed veritabanında yoktur.
- Eğitim, ince ayar veya veri kümesi yeniden üretimi yapılmaz.
- Kalıcı kullanıcı verisi, hesap, kimlik doğrulama veya yönetim paneli yoktur.

## Çalıştırma

Python 3.13 önerilir. Bağımlılıkları CPU PyTorch diziniyle kurun:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
streamlit run ai/streamlit_app.py
```

Uygulama varsayılan olarak `http://localhost:8501` adresinde açılır.

## Bölümler

| Bölüm | İçerik |
| --- | --- |
| Ana Sayfa | Proje özeti, veri kümesi/model sayaçları, demo sınırları |
| Atık Tespiti | Görüntü yükleme, YOLO26n V2/V2.1 ve SSD çıkarımı |
| Model Karşılaştırma | YOLO26n V2.1 ile SSDLite320'yi aynı ayarlarda karşılaştırma |
| Veritabanı | Seed veritabanı özeti, önceden tanımlı sorgular, kayıtlar |
| Proje Hakkında | Mimari, lisanslar, veri gizliliği ve bilimsel sınırlar |

## SQLite davranışı

- `data/seed/recyclevision_demo.sqlite3` değişmez seed dosyasıdır.
- Her tarayıcı oturumu için `.runtime/sessions/<oturum>.sqlite3` kopyası üretilir.
- Yüklemeler, çıkarım ve tespitler yalnızca bu geçici kopyaya yazılır.
- Uygulama yeniden başladığında geçici veriler kaybolur.
- Seed dosyası hiçbir zaman yazılmaz.

## Belgeler

- [Veri kaynakları ve lisanslar](KAYNAKLAR_VE_LISANSLAR.md)
- [Veri kaynakları ayrıntısı](docs/VERI_KAYNAKLARI.md)
- [Bilimsel sonuçlar ve protokol](docs/BILIMSEL_SONUCLAR.md)
- [Çevrim içi demo sınırları](docs/DEMO_SINIRLARI.md)
- [Streamlit Community Cloud dağıtım rehberi](docs/DAGITIM.md)

## Doğrulama

Yerel testler:

```bash
pip install -r requirements-dev.txt
pytest -q
```

Testler gerçek CPU çıkarımını, SQLite yazma/okuma ve oturum yalıtımını,
seed veritabanı bütünlüğünü ve beş arayüz bölümünü denetler.

## Dağıtım

Streamlit Community Cloud ayarları:

- Depo: özel GitHub deposu
- Dal: `main`
- Giriş dosyası: `ai/streamlit_app.py`
- Python: 3.13
- Apt paketleri: `packages.txt`
- Python bağımlılıkları: `requirements.txt`

Uygulama Linux/CPU üzerinde çalışır; CUDA kullanmaz. Herkese açık adres
dağıtım tamamlandıktan sonra bu bölüme eklenecektir.
