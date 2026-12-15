# SSD ve YOLO26n V2.1 Ortak Benchmark Değerlendirmesi

Oluşturulma: 2026-12-07T17:28:07.557480+03:00

- Veri kaynağı: SQLite `external_test_v1` (kind=benchmark)
- Görüntü sayısı: 2500
- Gerçek kutu sayısı: 8603
- Alt küme: tam benchmark
- Raporlama çalışma noktası: güven ≥ 0.25, IoU ≥ 0.5
- AP yöntemi: 101-noktalı interpole AP; P/R/F1 mikro (TP/FP/FN toplamı)

| Model | Precision | Recall | F1 | mAP@50 | mAP@50–95 | Görüntü/s | ms/görüntü |
|---|---:|---:|---:|---:|---:|---:|---:|
| SSD | 0.2681 | 0.0829 | 0.1266 | 0.1083 | 0.0593 | 88.51 | 11.30 |
| YOLO V2.1 | 0.7124 | 0.5854 | 0.6427 | 0.6392 | 0.4581 | 71.79 | 13.93 |

## Sınıf bazlı sonuçlar

| Model | Sınıf | Precision | Recall | F1 | AP@50 | AP@50–95 |
|---|---|---:|---:|---:|---:|---:|
| SSD | plastic | 0.1429 | 0.0004 | 0.0008 | 0.0534 | 0.0287 |
| SSD | metal | 0.0000 | 0.0000 | 0.0000 | 0.0619 | 0.0292 |
| SSD | glass | 0.4440 | 0.0984 | 0.1612 | 0.1940 | 0.1032 |
| SSD | paper_cardboard | 0.2221 | 0.2548 | 0.2373 | 0.1237 | 0.0763 |
| YOLO V2.1 | plastic | 0.6878 | 0.4987 | 0.5782 | 0.5600 | 0.3749 |
| YOLO V2.1 | metal | 0.6520 | 0.5827 | 0.6154 | 0.6045 | 0.4226 |
| YOLO V2.1 | glass | 0.7869 | 0.6739 | 0.7260 | 0.7434 | 0.5548 |
| YOLO V2.1 | paper_cardboard | 0.7024 | 0.5806 | 0.6357 | 0.6487 | 0.4802 |

## Ölçüm yöntemi

- Her iki model de aynı SQLite BLOB'larından, aynı sırayla okunan görüntülerle çalıştırıldı.
- SSD girişi 320×320'ye kendi transformu ile ölçeklenir; YOLO girişi imgsz=640.
- Gecikme, veritabanı çözme hariç PIL görüntüsünden tespit çıktısına kadar ölçüldü;
  CUDA senkronizasyonu dahil edildi.
