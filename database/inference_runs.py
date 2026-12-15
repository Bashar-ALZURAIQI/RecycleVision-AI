from dataclasses import dataclass
from importlib.metadata import version
from io import BytesIO
from time import perf_counter

from PIL import Image, ImageDraw, ImageFont

from ai.inference import extract_detections, run_inference
from database.core import json_text, transaction, utc_now
from database.images import get_image


# Bilimsel kayıt için çıkarım ayarlarının tek sözleşmesi.
PREDICT_OPTIONS = {
    "imgsz": 640,
    "max_det": 300,
    "iou": 0.7,
    "augment": False,
    "agnostic_nms": False,
    "device": "cpu",
}

CLASS_COLORS = {
    "plastic": (0, 114, 178),
    "metal": (213, 94, 0),
    "glass": (0, 158, 115),
    "paper_cardboard": (204, 121, 167),
}
CLASS_NAMES_TR = {
    "plastic": "Plastik", "metal": "Metal", "glass": "Cam", "paper_cardboard": "Kâğıt / karton",
}


@dataclass
class ModelRun:
    """Bir modelin veritabanına yazılmış çıkarım sonucu."""

    run_id: int
    detections: list[dict]
    annotated: Image.Image


def make_yolo_predictor(model, options=None):
    """Mevcut YOLO çıkarımını veritabanı predictor fabrikasına bağlar."""

    predict_options = {**PREDICT_OPTIONS, **(options or {})}

    def factory():
        def predict(image, threshold):
            result = run_inference(model, image, threshold, **predict_options)[0]
            return extract_detections(result, round_boxes=False)

        return predict

    return factory


def inference_settings(options=None):
    """YOLO çıkarım kaydında saklanacak ayarları üretir."""

    return {
        "pipeline": "yolo_rgb_v1",
        "ultralytics": version("ultralytics"),
        **PREDICT_OPTIONS,
        **(options or {}),
        "round_boxes": False,
    }


def ssd_inference_settings(options=None):
    """SSD çıkarım kaydında saklanacak ayarları üretir."""

    return {
        "pipeline": "ssd_rgb_v1",
        "torch": version("torch"),
        "torchvision": version("torchvision"),
        "input_size": 320,
        "preprocessing": "torchvision_ssdlite_transform",
        **(options or {}),
        "round_boxes": False,
    }


def normalize_detections(detections, width, height):
    """Piksel kutularını görüntü sınırına kırpar ve geçersizleri eler."""

    normalized = []
    for detection in detections:
        try:
            confidence = float(detection["confidence"])
            x1, y1, x2, y2 = (float(value) for value in detection["box"])
            class_code = str(detection["class"])
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError("Çıkarım tespiti eksik veya geçersiz.") from exc
        if not 0 <= confidence <= 1:
            raise ValueError("Çıkarım güven değeri 0 ile 1 arasında olmalıdır.")
        x1 = min(max(x1, 0.0), float(width))
        x2 = min(max(x2, 0.0), float(width))
        y1 = min(max(y1, 0.0), float(height))
        y2 = min(max(y2, 0.0), float(height))
        if x2 < x1:
            x1, x2 = x2, x1
        if y2 < y1:
            y1, y2 = y2, y1
        if x2 <= x1 or y2 <= y1:
            continue
        normalized.append({
            "class": class_code,
            "confidence": confidence,
            "box": [x1, y1, x2, y2],
        })
    normalized.sort(key=lambda item: item["confidence"], reverse=True)
    return normalized


def draw_detections(image, detections):
    """Veritabanındaki tespitleri yeniden çıkarım yapmadan çizer."""

    annotated = image.convert("RGB").copy()
    draw = ImageDraw.Draw(annotated)
    font = ImageFont.load_default()
    for detection in detections:
        x1, y1, x2, y2 = detection["box"]
        color = CLASS_COLORS.get(detection["class"], (220, 20, 60))
        draw.rectangle((x1, y1, x2, y2), outline=color, width=3)
        name = CLASS_NAMES_TR.get(detection["class"], detection["class"])
        label = f"{name} {detection['confidence']:.2f}"
        left, top, right, bottom = draw.textbbox((x1, y1), label, font=font)
        draw.rectangle((left - 2, top - 2, right + 2, bottom + 2), fill=color)
        draw.text((x1, y1), label, fill=(255, 255, 255), font=font)
    return annotated


def get_detections(conn, run_id):
    rows = conn.execute(
        """SELECT c.code, d.confidence, d.x1, d.y1, d.x2, d.y2
           FROM detections d JOIN classes c ON c.id = d.class_id
           WHERE d.run_id = ? ORDER BY d.ordinal""", (run_id,),
    )
    return [{"class": row[0], "confidence": row[1], "box": list(row)[2:]} for row in rows]


def compare_image(conn, image_id, threshold, predictors, *, settings=None,
                  settings_by_model=None):
    """Görüntüyü veritabanından çözer, eksik çıkarımları yazar ve sonuçları döndürür.

    ``predictors`` her model kodu için ``(image, threshold) -> tespit listesi``
    döndüren bir fabrika eşlemesidir. Aynı görüntü, model, eşik ve ayarlar için
    ikinci kez çıkarım yapılmaz. ``settings_by_model`` verilirse her model kendi
    ayar sözlüğüyle kaydedilir (ör. YOLO ve SSD farklı ön işleme kullanır).
    """

    threshold = round(float(threshold), 10)
    if not 0 <= threshold <= 1:
        raise ValueError("Güven eşiği 0 ile 1 arasında olmalıdır.")
    default_settings = json_text(settings if settings is not None else inference_settings())

    def settings_for(code):
        if settings_by_model and code in settings_by_model:
            return json_text(settings_by_model[code])
        return default_settings

    model_ids = dict(conn.execute("SELECT code, id FROM models"))
    missing = predictors.keys() - model_ids.keys()
    if missing:
        raise ValueError(f"Model kaydı bulunamadı: {sorted(missing)}")
    with Image.open(BytesIO(get_image(conn, image_id)["content"])) as stored:
        image = stored.convert("RGB")

    def lookup(model_id, model_settings):
        return conn.execute(
            """SELECT id FROM inference_runs
               WHERE image_id = ? AND model_id = ? AND confidence_threshold = ? AND settings = ?""",
            (image_id, model_id, threshold, model_settings),
        ).fetchone()

    prepared = {}
    ids = {}
    for code, factory in predictors.items():
        model_settings = settings_for(code)
        existing = lookup(model_ids[code], model_settings)
        if existing is not None:
            ids[code] = existing["id"]
            continue
        predict = factory()
        started = utc_now()
        clock = perf_counter()
        detections = normalize_detections(predict(image, threshold), image.width, image.height)
        duration = (perf_counter() - clock) * 1000
        prepared[code] = (model_settings, started, max(started, utc_now()), duration, detections)

    if prepared:
        with transaction(conn):
            for code, (model_settings, started, finished, duration, detections) in prepared.items():
                model_id = model_ids[code]
                run = conn.execute(
                    """INSERT INTO inference_runs(image_id, model_id, confidence_threshold, settings,
                                started_at, finished_at, duration_ms)
                       VALUES (?, ?, ?, ?, ?, ?, ?)
                       ON CONFLICT(image_id, model_id, confidence_threshold, settings) DO NOTHING
                       RETURNING id""",
                    (image_id, model_id, threshold, model_settings, started, finished, duration),
                ).fetchone()
                if run is None:
                    ids[code] = lookup(model_id, model_settings)["id"]
                    continue
                ids[code] = run["id"]
                conn.executemany(
                    """INSERT INTO detections(run_id, ordinal, class_id, confidence, x1, y1, x2, y2)
                       VALUES (?, ?, (SELECT id FROM classes WHERE code = ?), ?, ?, ?, ?, ?)""",
                    ((run["id"], index, d["class"], d["confidence"], *d["box"])
                     for index, d in enumerate(detections)),
                )

    runs = {}
    for code, run_id in ids.items():
        detections = get_detections(conn, run_id)
        runs[code] = ModelRun(run_id, detections, draw_detections(image, detections))
    return image, runs
