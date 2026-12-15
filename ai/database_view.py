import streamlit as st

from database.images import get_annotations, get_image
from database.inference_runs import get_detections
from database.queries import (
    DATASETS_SQL, DEMO_QUERIES, EVALUATIONS_SQL, HISTORY_SQL, IMAGE_SEARCH_SQL,
    MODELS_SQL, counted_page, history_params, overview, page_rows,
)


def table(rows, empty="Bu ölçütlere uyan kayıt bulunamadı."):
    if rows:
        st.dataframe(rows, hide_index=True, width="stretch")
    else:
        st.info(empty)


def query_table(conn, sql, params, key):
    count = counted_page(conn, sql, params)
    if not count:
        table([])
        return []
    size = 25
    st.caption(f"{count:,} kayıt".replace(",", "."))
    page = st.pagination((count + size - 1) // size, key=f"{key}:{params!r}")
    rows, _ = page_rows(conn, sql, params, page, size)
    table(rows)
    return rows


def show_overview(conn):
    stats = overview(conn)
    cols = st.columns(4)
    for col, label in zip(cols, ("Görüntü kaydı", "Yer gerçeği kutusu", "Model", "Değerlendirme")):
        col.metric(label, f"{stats[label]:,}".replace(",", "."))
    st.caption(f"{stats['Çıkarım']} çıkarım · {stats['Tespit']} tespit · {stats['Sınırı aşan kutu']} işaretli kutu")


def show_images(conn):
    st.caption(
        "Demo seed veritabanında üçüncü taraf görüntü BLOB'ları yer almaz. "
        "Yüklediğiniz görüntüler yalnızca bu oturumun geçici kopyasında saklanır."
    )
    options = dict(conn.execute("SELECT code, name FROM datasets ORDER BY name"))
    dataset = st.selectbox("Veri seti", [None, *options], format_func=lambda v: options.get(v, "Tümü"))
    splits = {None: "Tümü", "train": "Eğitim", "valid": "Doğrulama", "test": "Test", "upload": "Yükleme"}
    split = st.selectbox("Bölüm", list(splits), format_func=splits.__getitem__)
    search = st.text_input("Dosya adı veya SHA-256")
    params = {"dataset": dataset, "split": split, "search": search.strip()}
    rows = query_table(conn, IMAGE_SEARCH_SQL, params, "görüntüler")
    if rows:
        labels = {r["Kimlik"]: r["Özgün dosya"] for r in rows}
        selected = st.selectbox("Görüntü önizlemesi", [None, *labels],
                                format_func=lambda v: labels.get(v, "Görüntü seçin"))
        if selected is not None:
            image = get_image(conn, selected)
            st.image(image["content"], width="content", caption=image["original_filename"])
            st.caption("Ham görüntü SQLite BLOB kaydından okundu.")
            annotations = [
                dict(zip(("Sınıf", "Merkez X", "Merkez Y", "Genişlik", "Yükseklik", "Sınır taşması"), row))
                for row in get_annotations(conn, selected)
            ]
            table(annotations, "Bu görüntüde kayıtlı yer gerçeği kutusu yok.")


def model_filter(conn):
    options = dict(conn.execute("SELECT code, name FROM models ORDER BY name"))
    return st.selectbox("Model", [None, *options], format_func=lambda v: options.get(v, "Tümü"))


def show_history(conn):
    model = model_filter(conn)
    classes = dict(conn.execute("SELECT code, name_tr FROM classes ORDER BY id"))
    cls = st.selectbox("Tespit edilen sınıf", [None, *classes],
                       format_func=lambda v: classes.get(v, "Tümü"))
    first, last = st.columns(2)
    start = first.date_input("İlk gün (UTC)", value=None)
    end = last.date_input("Son gün (UTC)", value=None)
    try:
        params = history_params(model, cls, start, end)
    except ValueError as exc:
        st.warning(str(exc))
        return
    rows = query_table(conn, HISTORY_SQL, params, "geçmiş")
    if rows:
        selected = st.selectbox("Çıkarım kaydı", [None, *(r["Kimlik"] for r in rows)])
        if selected is not None:
            table([{"Sınıf": classes.get(d["class"], d["class"]), "Güven": d["confidence"],
                    "Piksel kutusu (XYXY)": d["box"]} for d in get_detections(conn, selected)],
                  "Bu çıkarımda tespit yok.")


def render_database(conn):
    st.subheader("Veritabanı özeti")
    show_overview(conn)
    st.caption(
        "Bu çevrim içi demo, telif ve gizlilik nedeniyle akademik veri kümesi "
        "görsellerini ve kişisel yüklemeleri içermez. Ölçüm kayıtları korunur; "
        "görüntü BLOB'ları yalnızca sizin yüklemelerinizle oluşur ve kalıcı değildir."
    )
    section = st.selectbox("Veritabanı görünümü", (
        "Veri setleri", "Kayıtlı görüntüler", "Tespit geçmişi",
        "Model kayıtları", "Performans sonuçları", "SQL sorguları",
    ))
    if section == "Veri setleri":
        table([dict(row) for row in conn.execute(DATASETS_SQL)])
    elif section == "Kayıtlı görüntüler":
        show_images(conn)
    elif section == "Tespit geçmişi":
        show_history(conn)
    elif section == "Model kayıtları":
        table([dict(row) for row in conn.execute(MODELS_SQL)])
    elif section == "Performans sonuçları":
        model = model_filter(conn)
        kinds = {None: "Tümü", "internal_validation": "İç doğrulama", "external_development": "Dış geliştirme"}
        kind = st.selectbox("Kapsam", list(kinds), format_func=kinds.__getitem__)
        query_table(conn, EVALUATIONS_SQL, {"model": model, "kind": kind}, "değerlendirmeler")
    else:
        label = st.selectbox("Salt okunur SQL örneği", list(DEMO_QUERIES))
        sql = DEMO_QUERIES[label]
        st.code(sql.strip(), language="sql")
        table([dict(row) for row in conn.execute(sql)])
