from hashlib import sha256
from io import BytesIO
from pathlib import PureWindowsPath

from PIL import Image

from database.core import ensure_dataset, json_text, transaction


MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_IMAGE_PIXELS = 16_000_000
MAX_IMAGE_SIDE = 6_000
ALLOWED_FORMATS = ("JPEG", "PNG")
ALLOWED_SUFFIXES = (".jpg", ".jpeg", ".png")


def safe_filename(filename):
    """Kullanıcı dosya adından dizin, kontrol karakteri ve aşırı uzunluğu atar."""

    name = PureWindowsPath(str(filename)).name
    name = "".join(character for character in name if character.isprintable()).strip()
    if not name:
        name = "goruntu"
    return name[:120]


def validate_upload(filename, content):
    """Yükleme boyutunu, uzantıyı, gerçek biçimi ve görüntü sınırlarını doğrular."""

    if not isinstance(content, (bytes, bytearray)) or not content:
        raise ValueError("Görüntü dosyası boş.")
    if len(content) > MAX_UPLOAD_BYTES:
        raise ValueError("Görüntü 10 MB sınırını aşıyor.")
    if PureWindowsPath(str(filename)).suffix.lower() not in ALLOWED_SUFFIXES:
        raise ValueError("Yalnızca JPG, JPEG ve PNG dosyaları kabul edilir.")
    try:
        with Image.open(BytesIO(content)) as image:
            width, height = image.size
            image_format = image.format
            if image_format not in ALLOWED_FORMATS:
                raise ValueError("Dosya içeriği JPEG veya PNG değil.")
            if width <= 0 or height <= 0:
                raise ValueError("Görüntü boyutları geçersiz.")
            if max(width, height) > MAX_IMAGE_SIDE or width * height > MAX_IMAGE_PIXELS:
                raise ValueError("Görüntü çözünürlüğü çok yüksek.")
            image.verify()
    except ValueError:
        raise
    except Exception as exc:
        # Ultralytics'in PIL yamaları bozuk dosyada farklı bir içe aktarma
        # hatası üretebilir; tümünü doğrulama hatasına dönüştür.
        raise ValueError("Dosya geçerli bir görüntü değil.") from exc
    return width, height, image_format


def image_metadata(content):
    try:
        with Image.open(BytesIO(content)) as image:
            result = (*image.size, image.format)
            image.verify()
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("Dosya geçerli bir görüntü değil.") from exc
    return result


def ensure_blob(conn, content, digest, metadata):
    width, height, image_format = metadata
    conn.execute(
        """INSERT INTO image_blobs(sha256, width, height, format, content)
           VALUES (?, ?, ?, ?, ?) ON CONFLICT(sha256) DO NOTHING""",
        (digest, width, height, image_format, content),
    )
    return conn.execute("SELECT id FROM image_blobs WHERE sha256 = ?", (digest,)).fetchone()[0]


def store_upload(conn, filename, content):
    width, height, image_format = validate_upload(filename, content)
    filename = safe_filename(filename)
    digest = sha256(content).hexdigest()
    metadata = (width, height, image_format)
    with transaction(conn):
        dataset_id = ensure_dataset(conn, "uploads", "Uygulama yüklemeleri", "uploads")
        blob_id = ensure_blob(conn, content, digest, metadata)
        conn.execute(
            """INSERT INTO images(dataset_id, blob_id, split, source_key, original_filename)
               VALUES (?, ?, 'upload', ?, ?)
               ON CONFLICT(dataset_id, split, source_key) DO NOTHING""",
            (dataset_id, blob_id, digest, filename),
        )
        return conn.execute(
            "SELECT id FROM images WHERE dataset_id = ? AND split = 'upload' AND source_key = ?",
            (dataset_id, digest),
        ).fetchone()[0]


def get_image(conn, image_id):
    row = conn.execute(
        """SELECT i.id, i.original_filename, i.split, i.source_metadata, d.code AS dataset,
                  b.content, b.sha256, b.width, b.height, b.format
           FROM images i JOIN image_blobs b ON b.id = i.blob_id
           JOIN datasets d ON d.id = i.dataset_id WHERE i.id = ?""",
        (image_id,),
    ).fetchone()
    if row is None:
        raise LookupError(f"Görüntü kaydı bulunamadı: {image_id}")
    return row


def get_annotations(conn, image_id):
    return conn.execute(
        """SELECT c.code AS class_code, a.x_center, a.y_center, a.width, a.height, a.outside_frame
           FROM annotations a JOIN classes c ON c.id = a.class_id
           WHERE a.image_id = ? ORDER BY a.ordinal""",
        (image_id,),
    ).fetchall()


def iter_dataset_images(conn, dataset_code, split):
    if split not in ("train", "valid", "test"):
        raise ValueError("Bölüm train, valid veya test olmalıdır.")
    dataset = conn.execute(
        "SELECT id, kind, available FROM datasets WHERE code = ?", (dataset_code,),
    ).fetchone()
    expected_kind = "benchmark" if split == "test" else "development"
    if dataset is None or not dataset["available"] or dataset["kind"] != expected_kind:
        raise ValueError("Veri seti bu bölümde kullanılamaz.")
    ids = conn.execute(
        "SELECT id FROM images WHERE dataset_id = ? AND split = ? ORDER BY id",
        (dataset["id"], split),
    )
    for (image_id,) in ids:
        yield get_image(conn, image_id), get_annotations(conn, image_id)


def insert_dataset_image(conn, dataset_id, split, key, original, metadata, content,
                         digest, dimensions, label_digest, annotations):
    blob_id = ensure_blob(conn, content, digest, dimensions)
    payload = json_text(metadata)
    row = conn.execute(
        """INSERT INTO images(dataset_id, blob_id, split, source_key, original_filename,
                              source_metadata, label_sha256)
           VALUES (?, ?, ?, ?, ?, ?, ?)
           ON CONFLICT(dataset_id, split, source_key) DO NOTHING RETURNING id""",
        (dataset_id, blob_id, split, key, original, payload, label_digest),
    ).fetchone()
    if row is not None:
        conn.executemany(
            """INSERT INTO annotations(image_id, ordinal, class_id, x_center, y_center, width, height)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            ((row["id"], ordinal, *label) for ordinal, label in enumerate(annotations)),
        )
        return
    existing = conn.execute(
        """SELECT id, blob_id, original_filename, source_metadata, label_sha256 FROM images
           WHERE dataset_id = ? AND split = ? AND source_key = ?""", (dataset_id, split, key),
    ).fetchone()
    labels = conn.execute(
        """SELECT class_id, x_center, y_center, width, height FROM annotations
           WHERE image_id = ? ORDER BY ordinal""", (existing["id"],),
    )
    if tuple(existing)[1:] != (blob_id, original, payload, label_digest) or [
        tuple(label) for label in labels
    ] != annotations:
        raise ValueError(f"Kayıtlı görüntü veya etiket kaynaktan farklı: {split}/{key}")
