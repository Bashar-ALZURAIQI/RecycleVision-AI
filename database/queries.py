from datetime import date, timedelta


DATASETS_SQL = """
SELECT d.code AS "Kod", d.name AS "Veri seti",
       CASE d.kind WHEN 'benchmark' THEN 'Dış benchmark' WHEN 'uploads' THEN 'Yükleme'
                   ELSE 'Geliştirme' END AS "Tür",
       CASE i.split WHEN 'train' THEN 'Eğitim' WHEN 'valid' THEN 'Doğrulama'
                    WHEN 'test' THEN 'Test' WHEN 'upload' THEN 'Yükleme' END AS "Bölüm",
       COUNT(i.id) AS "Görüntü", CASE d.available WHEN 1 THEN 'Yerel' ELSE 'Tarihsel' END AS "Kaynak"
FROM datasets d LEFT JOIN images i ON i.dataset_id = d.id
GROUP BY d.id, i.split ORDER BY d.code, i.split
"""

IMAGE_SQL = """
SELECT i.id AS "Kimlik", i.original_filename AS "Özgün dosya", d.name AS "Veri seti",
       CASE i.split WHEN 'train' THEN 'Eğitim' WHEN 'valid' THEN 'Doğrulama'
                    WHEN 'test' THEN 'Test' ELSE 'Yükleme' END AS "Bölüm",
       b.width AS "Genişlik", b.height AS "Yükseklik", b.format AS "Biçim",
       b.sha256 AS "SHA-256", i.created_at AS "Kayıt zamanı (UTC)",
       CASE WHEN i.label_sha256 IS NOT NULL THEN
         (SELECT COUNT(*) FROM annotations a WHERE a.image_id = i.id)
       END AS "Yer gerçeği kutusu"
FROM images i JOIN datasets d ON d.id = i.dataset_id JOIN image_blobs b ON b.id = i.blob_id
WHERE (:dataset IS NULL OR d.code = :dataset) AND (:split IS NULL OR i.split = :split)
ORDER BY i.id DESC
"""

IMAGE_SEARCH_SQL = IMAGE_SQL.replace(
    "ORDER BY i.id DESC",
    """AND (:search = '' OR instr(lower(i.original_filename), lower(:search)) > 0
         OR instr(lower(i.source_key), lower(:search)) > 0
         OR instr(b.sha256, lower(:search)) > 0)
       ORDER BY i.id DESC""",
)

HISTORY_SQL = """
SELECT r.id AS "Kimlik", m.name AS "Model", i.original_filename AS "Görüntü",
       r.started_at AS "Başlangıç (UTC)", r.finished_at AS "Bitiş (UTC)",
       r.confidence_threshold AS "Güven eşiği", ROUND(r.duration_ms, 2) AS "Süre (ms)",
       (SELECT COUNT(*) FROM detections t WHERE t.run_id = r.id) AS "Tespit",
       (SELECT ROUND(AVG(t.confidence), 4) FROM detections t WHERE t.run_id = r.id) AS "Ortalama güven"
FROM inference_runs r JOIN models m ON m.id = r.model_id JOIN images i ON i.id = r.image_id
WHERE (:model IS NULL OR m.code = :model)
  AND (:start IS NULL OR r.started_at >= :start)
  AND (:end IS NULL OR r.started_at < :end)
  AND (:class IS NULL OR EXISTS (
      SELECT 1 FROM detections t JOIN classes c ON c.id = t.class_id
      WHERE t.run_id = r.id AND c.code = :class
  ))
ORDER BY r.started_at DESC, r.id DESC
"""

MODELS_SQL = """
SELECT m.code AS "Kod", m.name AS "Model", m.family AS "Aile", m.architecture AS "Mimari",
       m.version AS "Sürüm", m.checkpoint_path AS "Göreli ağırlık yolu", m.sha256 AS "SHA-256",
       m.size_bytes AS "Bayt",
       CASE m.status WHEN 'reference' THEN 'Referans' WHEN 'candidate' THEN 'Aday'
                     WHEN 'experiment' THEN 'Deneysel' ELSE 'Emekli' END AS "Durum",
       (SELECT group_concat(code, ', ') FROM (
            SELECT c.code FROM model_classes mc JOIN classes c ON c.id = mc.class_id
            WHERE mc.model_id = m.id ORDER BY mc.output_index
       )) AS "Sınıflar"
FROM models m ORDER BY m.id
"""

EVALUATIONS_SQL = """
SELECT e.id AS "Kimlik", m.name AS "Model", d.name AS "Veri seti",
       CASE e.kind WHEN 'internal_validation' THEN 'İç doğrulama' ELSE 'Dış geliştirme' END AS "Kapsam",
       CASE e.origin WHEN 'historical' THEN 'Tarihsel aktarım' ELSE 'Yeni ölçüm' END AS "Köken",
       json_extract(e.parameters, '$.epoch') AS "Epoch", e.evaluated_at AS "Özgün zaman",
       e.imported_at AS "Kayıt zamanı (UTC)", e.precision AS "Kesinlik", e.recall AS "Duyarlılık",
       e.map50 AS "mAP50", e.map50_95 AS "mAP50-95", e.evidence_source AS "Kanıt"
FROM evaluations e JOIN models m ON m.id = e.model_id JOIN datasets d ON d.id = e.dataset_id
WHERE (:model IS NULL OR m.code = :model) AND (:kind IS NULL OR e.kind = :kind)
ORDER BY e.kind, e.model_id, e.id DESC
"""

BENCHMARK_SQL = """
SELECT e.id AS "Kimlik", m.name AS "Model", e.precision AS "Kesinlik", e.recall AS "Duyarlılık",
       CASE WHEN e.origin = 'measured' AND e.precision + e.recall > 0
            THEN 2 * e.precision * e.recall / (e.precision + e.recall)
            WHEN e.origin = 'measured' AND e.precision + e.recall = 0 THEN 0.0 END AS "F1",
       e.map50 AS "mAP50", e.map50_95 AS "mAP50-95",
       json_extract(e.timings, '$.milliseconds_per_image') AS "ms/görüntü",
       m.size_bytes AS "Ağırlık (bayt)",
       json_extract(e.parameters, '$.images') AS "Görüntü",
       e.evaluated_at AS "Ölçüm zamanı"
FROM evaluations e JOIN models m ON m.id = e.model_id JOIN datasets d ON d.id = e.dataset_id
WHERE e.kind = 'external_development' AND d.code = 'external_test_v1'
  AND e.origin = :origin
  AND (:origin = 'historical' OR e.evidence_source = 'task02_shared_benchmark')
ORDER BY e.map50_95 DESC, e.id
"""

CLASS_BENCHMARK_SQL = """
SELECT m.name AS "Model", c.name_tr AS "Sınıf", v.precision AS "Kesinlik",
       v.recall AS "Duyarlılık", v.map50 AS "AP50", v.map50_95 AS "AP50-95"
FROM evaluation_class_metrics v JOIN evaluations e ON e.id = v.evaluation_id
JOIN classes c ON c.id = v.class_id JOIN models m ON m.id = e.model_id
WHERE v.evaluation_id IN (:first, :second)
ORDER BY c.id, m.name
"""

DEMO_QUERIES = {
    "Veri seti ve bölüme göre görüntü sayısı": DATASETS_SQL,
    "Model ve sınıfa göre tespit sayısı ve ortalama güven": """
SELECT m.name AS "Model", c.name_tr AS "Sınıf", COUNT(*) AS "Tespit",
       ROUND(AVG(t.confidence), 4) AS "Ortalama güven"
FROM detections t JOIN inference_runs r ON r.id = t.run_id
JOIN models m ON m.id = r.model_id JOIN classes c ON c.id = t.class_id
GROUP BY m.id, c.id ORDER BY COUNT(*) DESC, m.name, c.id LIMIT 50
""",
    "Dondurulmuş benchmarkta modellerin karşılaştırması": """
SELECT m.name AS "Model", e.precision AS "Kesinlik", e.recall AS "Duyarlılık",
       e.map50 AS "mAP50", e.map50_95 AS "mAP50-95", e.evaluated_at AS "Özgün zaman"
FROM evaluations e JOIN models m ON m.id = e.model_id JOIN datasets d ON d.id = e.dataset_id
WHERE e.kind = 'external_development' AND e.origin = 'historical' AND d.code = 'external_test_v1'
ORDER BY e.map50_95 DESC, e.id LIMIT 50
""",
}


def benchmark_rows(conn, origin):
    return [dict(row) for row in conn.execute(BENCHMARK_SQL, {"origin": origin})]


def counted_page(conn, sql, params):
    return conn.execute("SELECT count(*) FROM (" + sql + ")", params).fetchone()[0]


def page_rows(conn, sql, params, page, size=25):
    if page < 1 or not 1 <= size <= 100:
        raise ValueError("Sayfa numarası veya boyutu geçersiz.")
    rows = conn.execute(
        sql + " LIMIT :size OFFSET :offset",
        {**params, "size": size + 1, "offset": (page - 1) * size},
    ).fetchall()
    return [dict(row) for row in rows[:size]], len(rows) > size


def history_params(model=None, detected_class=None, start: date | None = None,
                   end: date | None = None):
    if start and end and start > end:
        raise ValueError("Başlangıç tarihi bitiş tarihinden sonra olamaz.")
    return {"model": model, "class": detected_class,
            "start": start.isoformat() if start else None,
            "end": (end + timedelta(days=1)).isoformat() if end else None}


def overview(conn):
    return dict(conn.execute(
        """SELECT (SELECT count(*) FROM datasets) AS "Veri seti",
                  (SELECT count(*) FROM images) AS "Görüntü kaydı",
                  (SELECT count(*) FROM image_blobs) AS "Benzersiz BLOB",
                  (SELECT count(*) FROM annotations) AS "Yer gerçeği kutusu",
                  (SELECT count(*) FROM annotations WHERE outside_frame) AS "Sınırı aşan kutu",
                  (SELECT count(*) FROM models) AS "Model",
                  (SELECT count(*) FROM inference_runs) AS "Çıkarım",
                  (SELECT count(*) FROM detections) AS "Tespit",
                  (SELECT count(*) FROM evaluations) AS "Değerlendirme" """
    ).fetchone())
