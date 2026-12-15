# Bilimsel sonuçlar ve değerlendirme protokolü

## Ortak benchmark

Dondurulmuş dış geliştirme benchmarkı:

- 2.500 görüntü
- 8.603 yer gerçeği kutusu
- Dört sınıf: `plastic`, `metal`, `glass`, `paper_cardboard`
- Görüntüler SQLite BLOB'larından aynı sırayla okunmuştur.
- AP: 101 noktalı interpole AP
- IoU eşikleri: 0,50–0,95 (0,05 adım)
- Kesinlik, duyarlılık ve F1: güven ≥ 0,25 ve IoU ≥ 0,50; mikro ortalama
- YOLO girişi: `imgsz=640`
- SSD girişi: 320×320, Torchvision SSDLite dönüşümü

Benchmark geliştirme amaçlıdır; sonuçları daha önce incelendiği için kör test
değildir. Gelecekte bağımsız, görülmemiş bir test kümesi gerekir.

## Ortak protokolde ölçülen sonuçlar

| Model | Kesinlik | Duyarlılık | F1 | mAP@50 | mAP@50-95 | Görüntü/s | ms/görüntü |
|---|---:|---:|---:|---:|---:|---:|---:|
| SSD | 0,2681 | 0,0829 | 0,1266 | 0,1083 | 0,0593 | 88,51 | 11,30 |
| YOLO26n V2.1 | 0,7124 | 0,5854 | 0,6427 | 0,6392 | 0,4581 | 71,79 | 13,93 |

Hız değerleri akademik GPU ortamında (RTX 4050 Laptop, CUDA) alınmıştır.
Çevrim içi demo CPU üzerinde çalışır; bu tablodaki hızlar demo gecikmesi
olarak yorumlanmamalıdır.

### Sınıf bazlı sonuçlar

| Model | Sınıf | Kesinlik | Duyarlılık | F1 | AP@50 | AP@50-95 |
|---|---|---:|---:|---:|---:|---:|
| SSD | plastic | 0,1429 | 0,0004 | 0,0008 | 0,0534 | 0,0287 |
| SSD | metal | 0,0000 | 0,0000 | 0,0000 | 0,0619 | 0,0292 |
| SSD | glass | 0,4440 | 0,0984 | 0,1612 | 0,1940 | 0,1032 |
| SSD | paper_cardboard | 0,2221 | 0,2548 | 0,2373 | 0,1237 | 0,0763 |
| YOLO26n V2.1 | plastic | 0,6878 | 0,4987 | 0,5782 | 0,5600 | 0,3749 |
| YOLO26n V2.1 | metal | 0,6520 | 0,5827 | 0,6154 | 0,6045 | 0,4226 |
| YOLO26n V2.1 | glass | 0,7869 | 0,6739 | 0,7260 | 0,7434 | 0,5548 |
| YOLO26n V2.1 | paper_cardboard | 0,7024 | 0,5806 | 0,6357 | 0,6487 | 0,4802 |

## Tarihsel YOLO karşılaştırması

Aşağıdaki değerler Ultralytics'in tarihsel doğrulama/benchmark raporlarından
aktarılmıştır; ortak protokoldeki ölçümlerle birebir aynı yönteme dayanmaz.

| Model | Kesinlik | Duyarlılık | mAP@50 | mAP@50-95 |
|---|---:|---:|---:|---:|
| YOLO26n V2 | 0,5918 | 0,3847 | 0,4236 | 0,2813 |
| YOLO26n V2.1 | 0,7630 | 0,5556 | 0,6491 | 0,4640 |

YOLO26n V1 yalnızca kendi iç doğrulama kümesinde kayıtlıdır ve farklı bir
protokole ait olduğu için bu karşılaştırma tablosuna dahil edilmemiştir.

Ortak protokolde YOLO26n V2.1 için elde edilen mAP@50 = 0,6392 ve
mAP@50-95 = 0,4581, tarihsel 0,6491 / 0,4640 değerlerine yakındır. Bu,
değerlendiricinin tarihsel sonuçlarla tutarlı çalıştığını destekler; fark,
protokol ve giriş işleme ayrıntılarından kaynaklanabilir.

## Yorumlama sınırları

- SSD yalnızca 5 epoch, 2.000 eğitim görüntüsü ve 400 doğrulama görüntüsüyle
  eğitilmiştir. YOLO26n V2.1 daha geniş bir eğitim bütçesine sahiptir.
- SSD girişi 320×320, YOLO girişi 640×640'dır. Sonuçlar tek başına mimari
  üstünlüğüne atfedilemez.
- SSD'nin düşük duyarlılığı ve geri çağırması, kısa eğitim bütçesinin yanı sıra
  sınıf dengesizliği ve küçük nesnelerden etkilenmiş olabilir.
- Benchmark dondurulmuş bir geliştirme kümesidir; nihai kör test değildir.
- Bu demo, ölçümleri yeniden üretmez ve yeni eğitim yapmaz.

## Doğrulama kanıtları

Depoda aşağıdaki özet kanıtlar tutulur:

- `runs/benchmark_v2_1_comparison/benchmark_comparison.json`
- `runs/benchmark_v2_1_comparison/benchmark_comparison.csv`
- `runs/detect/waste_v2_1_yolo26n/results.csv`
- `runs/ssd_task02/evaluation/evaluation.md`
- `runs/ssd_task02/summary.json`
- `runs/ssd_task02/teslim/dogrulama.json`

Ham değerlendirme dosyalarındaki yerel yollar ve üçüncü taraf görüntüler
depo dışında tutulmuştur. SQLite seed veritabanı, ölçüm kimlikleri ve sınıf
metrikleriyle birlikte bu sayısal sonuçları taşır.
