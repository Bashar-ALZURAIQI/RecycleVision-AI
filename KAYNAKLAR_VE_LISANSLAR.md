# Kaynaklar ve lisans bildirimleri

## Proje ve veri kaynakları

RecycleVision AI, Atatürk Üniversitesi Zeki Sistemlere Giriş dersi kapsamında
hazırlanmış akademik bir nesne tespiti ve SQLite uygulamasıdır. Bu depo, yerel
akademik arşivin çevrim içi demo sürümüdür.

Waste V2.1 eğitim derlemesinde aşağıdaki kaynakların yerel kayıtlarında
CC BY 4.0 lisansı belirtilmiştir:

- WhiteMind YOLO-Waste Detection v1
- Waste Detection Dataset 1 v3
- General Waste Data v4
- Önceki araştırma arşivinden türetilen Waste V2 derlemesi

Dondurulmuş dış geliştirme benchmarkı TACO ve yerel kayıtlarda
"Garbage Classification" olarak geçen derlemeden oluşturulmuştur. TACO
açıklamaları CC BY 4.0'dır; görüntülerin bireysel hakları ayrıca
değerlendirilmelidir. "Garbage Classification" kaynağının dağıtım lisansı
yerel kayıtlardan kesin olarak doğrulanamamıştır.

**Bu nedenle depoda ve çevrim içi uygulamada üçüncü taraf veri kümesi
görselleri yoktur.** Yalnızca üst veri, model kayıtları ve sayısal ölçüm
sonuçları paylaşılır. Ayrıntılar: [Veri kaynakları](docs/VERI_KAYNAKLARI.md).

## Yazılım ve ön eğitim

| Kaynak | Kullanım ve bildirim |
| --- | --- |
| Ultralytics YOLO26n | Algılayıcı kodu ve YOLO ağırlık ailesi. Ultralytics AGPL-3.0 ve Enterprise koşulları sunar. Lisans metni `licenses/Ultralytics-LICENSE.txt` içinde. [Ultralytics](https://github.com/ultralytics/ultralytics) · [Lisans](https://www.ultralytics.com/license) |
| PyTorch / Torchvision | Tensör yürütme ve SSDLite320 MobileNetV3 Large. BSD tipi lisanslar. Bildirimler `licenses/`. SSD, Torchvision `COCO_V1` ağırlıklarından başlatıldı. [PyTorch](https://github.com/pytorch/pytorch/blob/main/LICENSE) · [Torchvision](https://github.com/pytorch/vision/blob/main/LICENSE) |
| Streamlit | Uygulama arayüzü, Apache-2.0. [Lisans](https://github.com/streamlit/streamlit/blob/develop/LICENSE) |
| SQLite | Python `sqlite3` üzerinden ilişkisel depolama. [Telif bildirimi](https://www.sqlite.org/copyright.html) |
| Python | Çalışma zamanı. [Python lisansı](https://docs.python.org/3/license.html) |
| OpenCV, NumPy, Pillow, Pandas, Altair | Görüntü işleme, sayısal işlem ve arayüz bağımlılıkları; kendi açık kaynak lisansları geçerlidir. |

## Algoritma kaynakları

- Liu ve diğerleri, *SSD: Single Shot MultiBox Detector*, ECCV 2016.
  [arXiv:1512.02325](https://arxiv.org/abs/1512.02325)
- Howard ve diğerleri, *Searching for MobileNetV3*, ICCV 2019.
  [arXiv:1905.02244](https://arxiv.org/abs/1905.02244)
- Lin ve diğerleri, *Microsoft COCO: Common Objects in Context*, ECCV 2014.
  [arXiv:1405.0312](https://arxiv.org/abs/1405.0312)

## Lisans kapsamı ve AGPL notu

- Projenin kendi kaynak kodu için bu depoda yeni bir açık kaynak lisansı
  atanmamıştır.
- YOLO ağırlıkları ve Ultralytics kodu AGPL-3.0 kapsamındadır. Uygulama
  herkese açık bir adreste çalıştığında AGPL'nin ağ üzerinden kaynak sunma
  yükümlülüğü doğabilir. Depo özel kaldığı sürece bu yükümlülüğün nasıl
  karşılanacağı yayın öncesinde hukuki olarak değerlendirilmelidir.
- Bu dosya üçüncü taraf izinleri vermez ve hukuki danışmanlık yerine geçmez.

## Gizlilik

- Seed veritabanında kişisel yükleme, dosya adı veya mutlak yol yoktur.
- Ziyaretçi yüklemeleri oturuma özel geçici SQLite kopyasında tutulur.
- Uygulama yeniden başladığında geçici veriler kaybolur.
- Streamlit kullanım istatistikleri kapatılmıştır.
- Uygulama hesap, çerez veya kullanıcı profili oluşturmaz.
