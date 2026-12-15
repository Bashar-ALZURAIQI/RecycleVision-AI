# Veri kaynakları ve lisans durumu

Bu depo, RecycleVision AI akademik projesinin **çevrim içi akademik demo** paketidir.
Yerel üretim arşivinin tamamı değildir.

## Dahil edilenler

- Dört sınıflı model sözleşmesi: `plastic`, `metal`, `glass`, `paper_cardboard`.
- YOLO26n V2, YOLO26n V2.1 ve SSDLite320 MobileNetV3 Large ağırlıkları.
- Dondurulmuş dış geliştirme benchmarkında ölçülmüş bilimsel sonuçlar.
- SQLite şeması, model kayıtları, değerlendirme metrikleri ve sınıf bazlı metrikler.
- Türkçe Streamlit arayüzü ve yerel doğrulama testleri.

## Dahil edilmeyenler

- 58.655 görüntülük üretim SQLite veritabanı (yaklaşık 4,42 GiB).
- Üçüncü taraf veri kümesi görselleri ve ham etiket dosyaları.
- Kullanıcı yüklemeleri ve kişisel dosya adları.
- Eğitim, doğrulama veya değerlendirme çıktılarındaki yerel makine yolları.
- YOLO26n V1 ve V2 AdamW ağırlıkları; bu modeller yalnızca tarihsel kayıt olarak tutulur.

## Eğitim verisi kaynakları

Waste V2.1 derlemesinde aşağıdaki kaynakların yerel kayıtlarında **CC BY 4.0**
lisansı belirtilmiştir:

- WhiteMind YOLO-Waste Detection v1
- Waste Detection Dataset 1 v3
- General Waste Data v4
- Önceki araştırma arşivinden türetilen Waste V2 derlemesi

Sınıf eşleme, desteklenmeyen sınıf içeren görüntülerin tamamen dışlanması,
tekilleştirme ve benchmark sızıntısı denetimi uygulanmıştır. Ayrıntılı kaynak
denetimi akademik arşivde tutulur; bu depoya ham veri veya görsel aktarılmaz.

## Dondurulmuş dış benchmark

- 2.500 görüntü, 8.603 yer gerçeği kutusu.
- Kaynaklar: TACO (Trash Annotations in Context) ve yerel kayıtlarda
  "Garbage Classification" olarak geçen derleme.
- TACO'nun açıklama lisansı CC BY 4.0'dır; görüntülerin bireysel hakları ayrıca
  değerlendirilmelidir.
- "Garbage Classification" kaynağının dağıtım lisansı yerel kayıtlardan kesin
  olarak doğrulanamamıştır.

Bu nedenle benchmark görselleri **hiçbir biçimde** bu depoya veya çevrim içi
uygulamaya yüklenmemiştir. Yalnızca sayısal ölçüm sonuçları ve üst veri
paylaşılmaktadır.

## Model ağırlıkları

- YOLO26n V2 ve V2.1, Ultralytics YOLO ailesindendir. Ultralytics kodu ve
  ağırlıkları AGPL-3.0 / Enterprise çift lisansı kapsamındadır. Lisans metni
  `licenses/Ultralytics-LICENSE.txt` içindedir.
- SSDLite320 MobileNetV3 Large, Torchvision'daki `COCO_V1` ağırlıklarından
  başlatılmış ve dört sınıflı başlıkla eğitilmiştir. Torchvision ve PyTorch
  BSD tipi lisanslar altındadır; bildirimler `licenses/` dizinindedir.
- Ağırlıklar yeniden eğitilmemiştir. Demo için yalnızca taşınabilir durum
  sözlüğü biçimine dönüştürülmüş, yerel yol ve eğitim argümanı üst verisi
  temizlenmiştir. Sayısal ağırlıklar değişmemiştir.

### AGPL notu

Uygulama herkese açık bir adreste çalıştığında AGPL-3.0'ın ağ üzerinden
kaynak sunma yükümlülüğü gündeme gelebilir. Depo özel kaldığı sürece bu
yükümlülüğün nasıl karşılanacağı yayın öncesinde hukuki olarak
değerlendirilmelidir. Bu depo bir lisans danışmanlığı sağlamaz.

## Veri gizliliği

- Seed veritabanında kişisel yükleme, dosya adı veya mutlak yol yoktur.
- Ziyaretçi yüklemeleri yalnızca oturuma özel geçici SQLite kopyasında tutulur.
- Uygulama yeniden başladığında geçici kopyalar kaybolur.
- Streamlit kullanım istatistikleri `gatherUsageStats = false` ile kapatılmıştır.
- Uygulama çerez, hesap veya kullanıcı profili oluşturmaz.
