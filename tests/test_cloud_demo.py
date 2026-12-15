"""Çevrim içi demo paketinin salt okunur ve çıkarım testleri.

Testler model eğitmez, veri kümesi üretmez ve üretim arşivine dokunmaz.
Geçici SQLite kopyaları yalnızca çalışma alanındaki ``.runtime`` altında oluşur.
"""

from __future__ import annotations

from hashlib import sha256
from io import BytesIO
import json
import re
import sqlite3
from uuid import uuid4

from PIL import Image
import pytest

from ai.inference import SUPPORTED_CLASSES, load_model, run_inference, V2_1_MODEL_PATH, V2_MODEL_PATH
from ai.ssd_model import (
    DEFAULT_SSD_CHECKPOINT,
    checkpoint_available,
    load_ssd_checkpoint,
    make_ssd_predictor,
    ssd_device,
)
from database.core import ROOT, connection
from database.images import store_upload, validate_upload
from database.inference_runs import compare_image, make_yolo_predictor, ssd_inference_settings
from database.queries import BENCHMARK_SQL, CLASS_BENCHMARK_SQL, benchmark_rows
from database.runtime import reset_session, seed_path, session_path


SEED_DB = ROOT / "data" / "seed" / "recyclevision_demo.sqlite3"
ABSOLUTE_PATH = re.compile(r"(?i)([A-Za-z]:\\|Users\\|AppData|OneDrive|Smart_Recycle)")


def png_bytes(color=(120, 160, 90), size=(320, 240)) -> bytes:
    buffer = BytesIO()
    Image.new("RGB", size, color).save(buffer, format="PNG")
    return buffer.getvalue()


def jpeg_bytes(size=(320, 240)) -> bytes:
    buffer = BytesIO()
    Image.new("RGB", size, (90, 120, 160)).save(buffer, format="JPEG", quality=90)
    return buffer.getvalue()


@pytest.fixture(scope="module")
def v2_model():
    return load_model(V2_MODEL_PATH)


@pytest.fixture(scope="module")
def v2_1_model():
    return load_model(V2_1_MODEL_PATH)


@pytest.fixture(scope="module")
def ssd_model():
    model, _ = load_ssd_checkpoint(device="cpu")
    return model


def test_seed_database_is_clean_and_integrity_checked():
    assert SEED_DB.is_file()
    with connection(seed_path(), readonly=True) as conn:
        assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
        for table in ("images", "image_blobs", "annotations", "inference_runs", "detections"):
            assert conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0] == 0
        assert conn.execute("SELECT count(*) FROM models").fetchone()[0] == 5
        assert conn.execute("SELECT count(*) FROM evaluations").fetchone()[0] == 101
        assert conn.execute("SELECT count(*) FROM classes").fetchone()[0] == 4


def test_seed_database_contains_no_absolute_or_personal_paths():
    with connection(seed_path(), readonly=True) as conn:
        tables = [row[0] for row in conn.execute(
            "SELECT name FROM sqlite_schema WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
        )]
        hits = []
        for table in tables:
            columns = [row[1] for row in conn.execute(f"PRAGMA table_info({table})")]
            text_columns = [
                column for column in columns
                if conn.execute(
                    f"SELECT typeof({column}) FROM {table} LIMIT 1"
                ).fetchone() in (None, ("text",))
            ]
            for row in conn.execute(f"SELECT * FROM {table}"):
                for column in text_columns:
                    value = row[column]
                    if isinstance(value, str) and ABSOLUTE_PATH.search(value):
                        hits.append((table, column, value[:120]))
        assert hits == []


def test_checked_in_model_hashes_match_seed_records():
    with connection(seed_path(), readonly=True) as conn:
        rows = conn.execute(
            "SELECT code, checkpoint_path, sha256, size_bytes FROM models"
        ).fetchall()
    checked = 0
    for row in rows:
        path = ROOT / row["checkpoint_path"]
        if not path.is_file():
            continue
        checked += 1
        assert path.stat().st_size == row["size_bytes"]
        assert sha256(path.read_bytes()).hexdigest() == row["sha256"]
    assert checked == 3


def test_upload_validation_rejects_invalid_payloads():
    assert validate_upload("ornek.png", png_bytes()) == (320, 240, "PNG")
    assert validate_upload("ornek.jpg", jpeg_bytes()) == (320, 240, "JPEG")

    with pytest.raises(ValueError):
        validate_upload("ornek.gif", png_bytes())
    with pytest.raises(ValueError):
        validate_upload("sahte.jpg", b"bu bir goruntu degil")
    with pytest.raises(ValueError):
        validate_upload("buyuk.jpg", b"x" * (10 * 1024 * 1024 + 1))

    huge = BytesIO()
    Image.new("RGB", (6001, 1), (0, 0, 0)).save(huge, format="PNG")
    with pytest.raises(ValueError):
        validate_upload("genis.png", huge.getvalue())


def test_session_copy_isolates_visitor_writes():
    token = uuid4().hex
    try:
        path = session_path(token)
        assert path != seed_path()
        with connection(path) as conn:
            assert conn.execute("SELECT count(*) FROM images").fetchone()[0] == 0
            store_upload(conn, "ziyaretci.png", png_bytes())
            assert conn.execute("SELECT count(*) FROM images").fetchone()[0] == 1
        with connection(seed_path(), readonly=True) as conn:
            assert conn.execute("SELECT count(*) FROM images").fetchone()[0] == 0
        reset_session(token)
        assert not path.exists()
        fresh = session_path(token)
        with connection(fresh) as conn:
            assert conn.execute("SELECT count(*) FROM images").fetchone()[0] == 0
    finally:
        reset_session(token)


def test_measured_benchmark_tables_are_available():
    with connection(seed_path(), readonly=True) as conn:
        measured = benchmark_rows(conn, "measured")
        historical = benchmark_rows(conn, "historical")
        assert {row["Model"] for row in measured} == {
            "YOLO26n V2.1", "SSDLite320 MobileNetV3 Large",
        }
        assert all(row["mAP50"] > 0 for row in measured)
        assert {row["Model"] for row in historical} == {
            "YOLO26n V2 MuSGD", "YOLO26n V2.1",
        }
        rows = conn.execute(
            CLASS_BENCHMARK_SQL, {"first": 100, "second": 101}
        ).fetchall()
        assert len(rows) == 8
        assert conn.execute(BENCHMARK_SQL, {"origin": "measured"}).fetchall()


def test_yolo_models_load_and_run_on_cpu(v2_model, v2_1_model):
    image = Image.new("RGB", (320, 240), (110, 140, 90))
    for model in (v2_model, v2_1_model):
        assert list(model.names.values()) == SUPPORTED_CLASSES
        result = run_inference(
            model, image, 0.25, imgsz=640, max_det=300, device="cpu", verbose=False
        )[0]
        assert result.boxes is not None


def test_ssd_checkpoint_loads_without_windows_objects(ssd_model):
    assert checkpoint_available()
    assert DEFAULT_SSD_CHECKPOINT.is_file()
    predictor = make_ssd_predictor(ssd_model, ssd_device())()
    detections = predictor(Image.new("RGB", (320, 240), (110, 140, 90)), 0.5)
    assert isinstance(detections, list)
    for detection in detections:
        assert detection["class"] in SUPPORTED_CLASSES
        assert 0.0 <= detection["confidence"] <= 1.0


def test_sqlite_inference_is_stored_and_reused(v2_1_model, ssd_model):
    token = uuid4().hex
    try:
        path = session_path(token)
        predictors = {
            "yolo26n_v2_1": make_yolo_predictor(v2_1_model),
            "ssdlite320_mobilenetv3": make_ssd_predictor(ssd_model, ssd_device()),
        }
        settings = {"ssdlite320_mobilenetv3": ssd_inference_settings()}
        with connection(path) as conn:
            image_id = store_upload(conn, "test.jpg", jpeg_bytes())
            _, first = compare_image(conn, image_id, 0.5, predictors, settings_by_model=settings)
            first_ids = {code: run.run_id for code, run in first.items()}
            assert set(first_ids) == set(predictors)
            run_count = conn.execute("SELECT count(*) FROM inference_runs").fetchone()[0]
            detection_count = conn.execute("SELECT count(*) FROM detections").fetchone()[0]
            _, second = compare_image(conn, image_id, 0.5, predictors, settings_by_model=settings)
            assert {code: run.run_id for code, run in second.items()} == first_ids
            assert conn.execute("SELECT count(*) FROM inference_runs").fetchone()[0] == run_count
            assert conn.execute("SELECT count(*) FROM detections").fetchone()[0] == detection_count
            assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    finally:
        reset_session(token)


def test_all_five_streamlit_sections_render():
    from streamlit.testing.v1 import AppTest

    app = AppTest.from_file(str(ROOT / "ai" / "streamlit_app.py"), default_timeout=90)
    app.run()
    assert not app.exception
    for section in (
        "Ana Sayfa", "Atık Tespiti", "Model Karşılaştırma", "Veritabanı", "Proje Hakkında",
    ):
        app.sidebar.radio[0].set_value(section)
        app.run()
        assert not app.exception, f"{section}: {app.exception}"
