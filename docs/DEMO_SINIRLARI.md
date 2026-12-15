# Çevrim içi demo sınırları

## Dağıtım modeli

- Uygulama Streamlit Community Cloud üzerinde çalışır.
- Yürütme ortamı Linux/CPU'dur; CUDA kullanılmaz.
- Streamlit süreci boşta kaldığında uykuya geçebilir; ilk açılış gecikebilir.
- Konteyner yeniden başladığında dosya sistemi sıfırlanır.

## SQLite davranışı

- `data/seed/recyclevision_demo.sqlite3` değişmez seed dosyasıdır.
- Her tarayıcı oturumu için `.runtime/sessions/<oturum>.sqlite3` kopyası üretilir.
- Yüklemeler, çıkarım kayıtları ve tespitler yalnızca bu kopyaya yazılır.
- Aynı anda farklı oturumlar birbirinin yüklemelerini görmez.
- Uygulama yeniden başladığında veya oturum sıfırlandığında veriler kaybolur.
- Seed dosyası hiçbir zaman yazılmaz; kopya üzerinden çalışılır.
- Demo veritabanında üçüncü taraf görüntü BLOB'ları yoktur.

## Yükleme sınırları

- En fazla 10 MB dosya.
- Yalnızca JPG, JPEG ve PNG.
- En fazla 6.000 piksel kenar ve 16 megapiksel.
- Dosya içeriği gerçek JPEG/PNG olarak doğrulanır.
- Geçersiz veya bozuk görüntüler çıkarımdan önce reddedilir.

## Model ve çıkarım

- YOLO26n V2, YOLO26n V2.1 ve SSDLite320 MobileNetV3 Large yerel ağırlıklardan
  yüklenir; başlangıçta model indirilmez.
- Eğitim, ince ayar, veri kümesi oluşturma veya benchmark yeniden çalıştırma yoktur.
- Modeller süreç belleğinde önbelleğe alınır.
- CPU çıkarımı GPU'dan yavaştır; demo etkileşimi buna göre tasarlanmıştır.
- Model çıktıları yalnızca dört sınıfı içerir; "Reject" ayrı bir karar katmanıdır
  ve bu demoda uygulanmaz.

## Güvenlik ve gizlilik

- Veritabanı bağlantıları yalnızca önceden tanımlı SQL sorgularını kullanır.
- Kullanıcıdan serbest SQL alınmaz.
- Seed veritabanı salt okunur bağlantıyla görüntülenir.
- Yol denetimi çalışma alanı dışına çıkmayı ve bağlantı noktalarını engeller.
- Sırlar, API anahtarları ve kullanıcı hesapları yoktur.
- Streamlit kullanım istatistikleri kapatılmıştır.
- Herkese açık bağlantıyı bilen herkes uygulamayı kullanabilir; demo, kişisel
  veya hassas görüntü yüklemek için tasarlanmamıştır.

## Kaynak sınırları

- Streamlit Community Cloud'un CPU, bellek ve disk sınırları geçerlidir.
- Aynı anda çok sayıda ziyaretçi CPU çıkarımını yavaşlatabilir.
- Uzun süreli toplu çıkarım, kuyruk veya arka plan işi desteği yoktur.
- Kalıcı veritabanı, kullanıcı hesabı, kimlik doğrulama veya yönetim paneli yoktur.
- Üretim veritabanı, ham veri kümeleri ve eğitim checkpoint'leri bilinçli olarak
  bu demoya dahil edilmemiştir.
