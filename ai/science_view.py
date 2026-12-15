import streamlit as st

from ai.database_view import show_overview, table
from database.queries import BENCHMARK_SQL, CLASS_BENCHMARK_SQL, DATASETS_SQL, MODELS_SQL, benchmark_rows


def measured_summary(conn):
    return benchmark_rows(conn, "measured")


def render_home(conn):
    st.write("Zeki Sistemlere Giriş · Atatürk Üniversitesi")
    st.write("Görüntülerde plastik, metal, cam ve kâğıt/karton tespiti yapan, "
             "sonuçları oturuma özel SQLite kopyasında saklayan akademik demo.")
    st.info(
        "Çevrim içi akademik demo sürümü. CPU üzerinde gerçek YOLO26n ve "
        "SSDLite320 çıkarımı yapılır; model eğitimi, veri kümesi yeniden üretimi "
        "ve kalıcı kullanıcı verisi yoktur."
    )
    show_overview(conn)
    st.caption(
        "Seed veritabanında üçüncü taraf görüntü BLOB'ları yoktur. Bilimsel "
        "ölçümler 2.500 görüntülük dondurulmuş dış geliştirme benchmarkında "
        "alınmıştır; görüntü sayacı yalnızca bu oturumdaki yüklemeleri sayar."
    )
    st.subheader("Model performansı")
    rows = measured_summary(conn)
    table([{key: row[key] for key in ("Model", "mAP50", "mAP50-95", "ms/görüntü")}
           for row in rows], "Ortak benchmark ölçümü bulunamadı.")
    st.subheader("Veri setleri")
    table([dict(row) for row in conn.execute(DATASETS_SQL)])
    st.subheader("Kayıtlı modeller")
    table([{key: row[key] for key in ("Model", "Mimari", "Durum")}
           for row in conn.execute(MODELS_SQL)])
    st.caption(
        "V1 ve V2 AdamW tarihsel kayıtlardır; ağırlıkları bu çevrim içi demo "
        "paketinde yer almaz. V2, V2.1 ve SSD ağırlıkları paket içindedir."
    )


def render_benchmarks(conn):
    st.subheader("Ortak dış geliştirme benchmarkı")
    rows = measured_summary(conn)
    if rows:
        st.caption("Rapor noktası güven ≥ 0,25 ve IoU ≥ 0,50. Kesinlik, duyarlılık ve F1 mikro ortalamadır.")
        st.bar_chart([{"Model": r["Model"], "mAP50": r["mAP50"], "mAP50-95": r["mAP50-95"]}
                      for r in rows], x="Model", y=["mAP50", "mAP50-95"],
                     x_label="Algılayıcı", y_label="Ortalama AP", stack=False)
        table([{k: v for k, v in r.items() if k != "Kimlik"} for r in rows])
        if len(rows) == 2:
            table([dict(row) for row in conn.execute(CLASS_BENCHMARK_SQL,
                   {"first": rows[0]["Kimlik"], "second": rows[1]["Kimlik"]})])
    else:
        st.info("Ortak benchmark kaydı bulunamadı.")
    st.subheader("Tarihsel YOLO sürüm karşılaştırması")
    history = benchmark_rows(conn, "historical")
    table([{k: r[k] for k in ("Model", "Kesinlik", "Duyarlılık", "mAP50", "mAP50-95", "Ölçüm zamanı")}
           for r in history])
    st.caption("Tarihsel Ultralytics raporu ve ortak ölçüm ayrı protokollere dayanır. "
               "Ortak ölçümde model giriş boyutları ve eğitim bütçeleri farklıdır. "
               "Tablodaki hız değerleri akademik GPU ölçümüdür; demo CPU üzerinde çalışır.")
    with st.expander("Ortak karşılaştırmanın SQL sorgusu"):
        st.code(BENCHMARK_SQL.strip(), language="sql")


def render_about():
    st.subheader("Akademik amaç")
    st.write("Atatürk Üniversitesi Zeki Sistemlere Giriş dersi kapsamında nesne tespitinin, "
             "veritabanı mühendisliğinin ve bilimsel değerlendirmenin aynı iş akışında gösterilmesi.")
    st.info(
        "Bu uygulama çevrim içi akademik demo sürümüdür. Yerel akademik arşivin tamamı "
        "değildir; 58.655 görüntülük üretim veritabanı ve üçüncü taraf veri kümesi "
        "görselleri telif/gizlilik nedeniyle yüklenmemiştir."
    )
    st.subheader("Sistem mimarisi")
    st.write("Görüntü yükleme → boyut/biçim doğrulama → SHA-256 ile SQLite BLOB kaydı → "
             "SQLite’tan RGB okuma → YOLO26n veya SSDLite çıkarımı → sonuçların SQLite’a "
             "yazılması → kutuların ekranda çizilmesi.")
    st.write("YOLO26n tek aşamalı bir algılayıcıdır. SSDLite320, MobileNetV3 Large omurgası ve "
             "çok ölçekli tespit başlıkları kullanır. Her iki model de CPU üzerinde çalışır.")
    st.write("SQLite, görüntü üyeliklerini ve tekilleştirilmiş ham BLOB’ları ayrı tablolarda tutar. "
             "Model, çıkarım, tespit ve değerlendirme kayıtları yabancı anahtarlarla ilişkilidir. "
             "Seed veritabanı değişmezdir; her ziyaretçi oturumu kendi geçici kopyasında çalışır.")
    st.subheader("Veri, lisans ve gizlilik")
    st.write("Seed veritabanında yalnızca veri kümesi üst verisi, model kayıtları ve bilimsel "
             "değerlendirme sonuçları bulunur; üçüncü taraf görüntü BLOB’ları ve kişisel "
             "yüklemeler paket dışındadır. Ziyaretçi yüklemeleri oturuma özel geçici kopyada "
             "tutulur ve uygulama yeniden başladığında silinir.")
    st.write("YOLO ağırlıkları Ultralytics AGPL-3.0 kapsamındadır; PyTorch ve Torchvision "
             "BSD tipi lisanslarla dağıtılır. Ayrıntılar depodaki `KAYNAKLAR_VE_LISANSLAR.md` "
             "ve `licenses/` dizinindedir.")
    st.subheader("Katkı ve bilimsel sınırlar")
    st.write("Önceki araştırma arşivinin veri hazırlama, YOLO eğitimi ve dış benchmark "
             "çalışmalarından yararlanıldı. SSD mimarisi Torchvision tabanlıdır.")
    st.write("Dış küme geliştirme amaçlıdır ve kör test değildir. SSD’nin küçük eğitim alt kümesi, "
             "kısa eğitim bütçesi ve farklı giriş çözünürlüğü sonuçların mimariye tek başına "
             "atfedilmesini sınırlar. Ölçümlerdeki hız değerleri akademik GPU ortamında alınmıştır; "
             "bu demoda çıkarım CPU üzerinde yapılır.")
    st.subheader("Gelecek çalışma")
    st.write("Bağımsız kör test, eşit eğitim bütçesiyle karşılaştırma ve akademik teslim paketi.")
