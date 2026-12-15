from collections import Counter
from hashlib import sha256
from io import BytesIO
import sqlite3
import sys
from pathlib import Path
from uuid import uuid4

# Streamlit giriş dosyasını ai/ alt dizininden çalıştırır; depo kökünü
# paket içe aktarımları için yola ekle.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from PIL import Image
import streamlit as st

from ai.database_view import render_database
from ai.inference import (
    V2_MODEL_PATH,
    V2_1_MODEL_PATH,
    extract_detections,
    load_model,
    run_inference,
)
from ai.ssd_model import (
    SSD_MODEL_CODE,
    checkpoint_available,
    load_ssd_checkpoint,
    make_ssd_predictor,
    ssd_device,
)
from ai.science_view import render_about, render_benchmarks, render_home
from database.core import connection, initialize
from database.images import store_upload, validate_upload
from database.inference_runs import (
    CLASS_NAMES_TR,
    compare_image,
    make_yolo_predictor,
    ssd_inference_settings,
)
from database.runtime import cleanup_stale, reset_session, session_path


ORIGINAL_IMAGE_WIDTH = 320
MODEL_IMAGE_WIDTH = 500
MODEL_TITLES = {"yolo26n_v2": "V2", "yolo26n_v2_1": "V2.1", SSD_MODEL_CODE: "SSD"}
MODEL_LABELS = {
    "yolo26n_v2": "YOLO26n V2 MuSGD",
    "yolo26n_v2_1": "YOLO26n V2.1",
    SSD_MODEL_CODE: "SSDLite320 MobileNetV3 Large",
}
DEMO_BANNER = (
    "Çevrim içi akademik demo sürümü · CPU çıkarımı · "
    "SQLite oturuma özel geçici kopya · kalıcı değil"
)


def ensure_session():
    """Her tarayıcı oturumu için ayrı bir geçici veritabanı anahtarı üretir."""

    if "db_token" not in st.session_state:
        st.session_state["db_token"] = uuid4().hex
        cleanup_stale()
    return st.session_state["db_token"]


def prepare_image(content):
    return Image.open(BytesIO(content)).convert("RGB")


def analyze_image(
    image,
    model,
    confidence_threshold=0.25,
):
    results = run_inference(
        model=model,
        image=image,
        confidence_threshold=confidence_threshold,
    )

    result = results[0]

    annotated_image = result.plot()[..., ::-1].copy()

    detections = extract_detections(result)

    return annotated_image, detections


def get_image_id(uploaded_file):
    return sha256(
        uploaded_file.getvalue()
    ).hexdigest()


@st.cache_resource
def get_v2_model():
    return load_model(V2_MODEL_PATH)


@st.cache_resource
def get_v2_1_model():
    return load_model(V2_1_MODEL_PATH)


@st.cache_resource
def get_ssd_model():
    model, _ = load_ssd_checkpoint(device=ssd_device())
    return model


def get_database_path():
    path = session_path(ensure_session())
    initialize(path)
    return path


def make_detection_rows(detections):
    rows = []

    for index, detection in enumerate(
        detections,
        start=1,
    ):
        rows.append(
            {
                "#": index,
                "Sınıf": detection["class"],
                "Güven": round(
                    detection["confidence"],
                    3,
                ),
            }
        )

    return rows


def get_best_detection(detections):
    if not detections:
        return None

    return max(
        detections,
        key=lambda detection: detection["confidence"],
    )


def show_model_panel(
    title,
    subtitle,
    annotated_image,
    detections,
):
    st.markdown(
        f"### {title}"
    )

    st.caption(
        subtitle
    )

    best_detection = get_best_detection(
        detections
    )

    if best_detection:
        metric_column_1, metric_column_2 = st.columns(2)

        with metric_column_1:
            st.metric(
                "En yüksek sınıf",
                CLASS_NAMES_TR.get(best_detection["class"], best_detection["class"]),
            )

        with metric_column_2:
            st.metric(
                "En yüksek güven",
                f"{best_detection['confidence']:.2f}",
            )
    else:
        metric_column_1, metric_column_2 = st.columns(2)

        with metric_column_1:
            st.metric(
                "En yüksek sınıf",
                "Yok",
            )

        with metric_column_2:
            st.metric(
                "En yüksek güven",
                "0.00",
            )

    st.image(
        annotated_image,
        caption=f"{title} tespit sonucu",
        width=MODEL_IMAGE_WIDTH,
    )

    st.metric(
        "Toplam tespit",
        len(detections),
    )

    rows = make_detection_rows(
        detections
    )

    if rows:
        for row in rows:
            row["Sınıf"] = CLASS_NAMES_TR.get(row["Sınıf"], row["Sınıf"])
        st.dataframe(
            rows,
            hide_index=True,
            height=220,
            width="stretch",
        )
    else:
        st.warning(
            "Seçilen eşiğin üzerinde desteklenen "
            "bir nesne tespit edilmedi."
        )


def render_detection(codes=None, *, key="tespit"):
    st.caption(
        "Sonuçlar oturumunuza özel geçici SQLite kopyasına yazılır. "
        "Aynı görüntü ve ayarlarda kayıtlı sonuç yeniden kullanılır. "
        "Yükleme sınırı: 10 MB; biçimler: JPG, JPEG, PNG."
    )
    threshold = st.slider("Güven eşiği", 0.05, 0.90, 0.50, 0.05, key=f"{key}_eşik")
    st.session_state.setdefault(f"{key}_tested", set())
    st.session_state.setdefault(f"{key}_version", 0)
    tested = st.session_state[f"{key}_tested"]
    upload_col, reset_col = st.columns([5, 1], vertical_alignment="bottom")
    uploaded = upload_col.file_uploader(
        "Atık görüntülerini yükleyin", type=["jpg", "jpeg", "png"],
        accept_multiple_files=True,
        key=f"{key}_{st.session_state[f'{key}_version']}",
    )
    if reset_col.button("Oturumu sıfırla", key=f"{key}_reset", width="stretch"):
        tested.clear()
        reset_session(ensure_session())
        st.session_state[f"{key}_version"] += 1
        st.rerun()

    available = [code for code in MODEL_LABELS if code != SSD_MODEL_CODE or checkpoint_available()]
    if codes is None:
        codes = st.multiselect("Algılayıcılar", available, default=available[:2],
                               format_func=MODEL_LABELS.__getitem__, key=f"{key}_modeller")
    missing = set(codes) - set(available)
    if missing:
        st.warning("SSD ağırlık dosyası bulunamadı. Mevcut algılayıcılarla devam edebilirsiniz.")
        codes = [code for code in codes if code in available]
    if not uploaded:
        st.info("Çıkarım yapmak için bir görüntü yükleyin.")
        return
    if not codes:
        st.info("En az bir algılayıcı seçin.")
        return

    filenames = [item.name for item in uploaded]
    if len(set(filenames)) != len(filenames):
        occurrences = Counter(filenames)
        filenames = [
            f"{name} ({i + 1})" if occurrences[name] > 1 else name
            for i, name in enumerate(filenames)
        ]
    selected = st.selectbox("Görüntü seçin", filenames, key=f"{key}_görüntü")
    upload = uploaded[filenames.index(selected)]
    content = upload.getvalue()
    try:
        validate_upload(upload.name, content)
        prepare_image(content)
    except (OSError, ValueError) as exc:
        st.error(f"Görüntü doğrulanamadı: {exc}")
        return

    predictors = {
        "yolo26n_v2": lambda: make_yolo_predictor(get_v2_model())(),
        "yolo26n_v2_1": lambda: make_yolo_predictor(get_v2_1_model())(),
        SSD_MODEL_CODE: lambda: make_ssd_predictor(get_ssd_model(), ssd_device())(),
    }
    settings = {SSD_MODEL_CODE: ssd_inference_settings()} if SSD_MODEL_CODE in codes else {}
    try:
        with connection(get_database_path()) as conn:
            image_id = store_upload(conn, upload.name, content)
            image, runs = compare_image(conn, image_id, threshold,
                                        {code: predictors[code] for code in codes},
                                        settings_by_model=settings)
    except (OSError, ValueError, LookupError, RuntimeError, sqlite3.Error) as exc:
        st.error(f"Görüntü işlenemedi: {exc}")
        return

    tested.add(get_image_id(upload))
    with st.container(horizontal=True):
        st.metric("Yüklenen", len(uploaded))
        st.metric("Test edilen", len(tested))
        for code in codes:
            st.metric(f"{MODEL_TITLES[code]} tespitleri", len(runs[code].detections))

    st.subheader("Özgün görüntü")
    st.image(image, caption=selected, width=ORIGINAL_IMAGE_WIDTH)
    for col, code in zip(st.columns(len(codes)), codes):
        run = runs[code]
        with col:
            show_model_panel(MODEL_TITLES[code], MODEL_LABELS[code], run.annotated, run.detections)
            st.caption(f"SQLite çıkarım kaydı #{run.run_id}")


def main():
    st.set_page_config(page_title="RecycleVision AI", page_icon="♻️", layout="wide")
    ensure_session()
    st.sidebar.caption("Çevrim içi akademik demo sürümü")
    st.sidebar.caption("CPU · oturuma özel geçici SQLite")
    section = st.sidebar.radio(
        "Bölümler", ("Ana Sayfa", "Atık Tespiti", "Model Karşılaştırma", "Veritabanı", "Proje Hakkında"),
        key="uygulama_bölümü",
    )
    st.title("RecycleVision AI" if section == "Ana Sayfa" else section)
    if section == "Ana Sayfa":
        st.caption("Yapay Zekâ ve Bilgisayarlı Görü Tabanlı Akıllı Atık Tespit ve Analiz Sistemi")
    st.caption(DEMO_BANNER)
    if section == "Proje Hakkında":
        render_about()
        return
    if section == "Atık Tespiti":
        render_detection()
        return
    if section == "Model Karşılaştırma":
        st.caption("YOLO26n V2.1 ve SSDLite320 MobileNetV3 Large · aynı görüntü ve güven eşiği")
        render_detection(("yolo26n_v2_1", SSD_MODEL_CODE), key="karşılaştırma")
    try:
        with connection(get_database_path(), readonly=True) as conn:
            if section == "Ana Sayfa":
                render_home(conn)
            elif section == "Veritabanı":
                render_database(conn)
            else:
                render_benchmarks(conn)
    except (OSError, ValueError, sqlite3.Error) as exc:
        st.error(f"Veritabanı okunamadı: {exc}")


if __name__ == "__main__":
    main()
