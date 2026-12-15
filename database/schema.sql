-- Şema 1. Yer gerçeği normalize XYWH, çıkarım kutuları piksel XYXY kullanır.
CREATE TABLE datasets (
    id INTEGER PRIMARY KEY,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    kind TEXT NOT NULL CHECK (kind IN ('development', 'benchmark', 'uploads')),
    source_path TEXT,
    available INTEGER NOT NULL DEFAULT 1 CHECK (available IN (0, 1))
) STRICT;

CREATE TABLE classes (
    id INTEGER PRIMARY KEY,
    code TEXT NOT NULL UNIQUE,
    name_tr TEXT NOT NULL
) STRICT;

INSERT INTO classes VALUES
    (0, 'plastic', 'Plastik'), (1, 'metal', 'Metal'),
    (2, 'glass', 'Cam'), (3, 'paper_cardboard', 'Kâğıt / karton');

CREATE TABLE image_blobs (
    id INTEGER PRIMARY KEY,
    sha256 TEXT NOT NULL UNIQUE CHECK (length(sha256) = 64 AND sha256 NOT GLOB '*[^0-9a-f]*'),
    width INTEGER NOT NULL CHECK (width > 0),
    height INTEGER NOT NULL CHECK (height > 0),
    format TEXT NOT NULL CHECK (format <> ''),
    content BLOB NOT NULL CHECK (length(content) > 0)
) STRICT;

CREATE TABLE images (
    id INTEGER PRIMARY KEY,
    dataset_id INTEGER NOT NULL REFERENCES datasets(id),
    blob_id INTEGER NOT NULL REFERENCES image_blobs(id),
    split TEXT NOT NULL CHECK (split IN ('train', 'valid', 'test', 'upload')),
    source_key TEXT NOT NULL CHECK (source_key <> ''),
    original_filename TEXT NOT NULL CHECK (original_filename <> ''),
    source_metadata TEXT NOT NULL DEFAULT '{}' CHECK (json_valid(source_metadata)),
    label_sha256 TEXT CHECK (length(label_sha256) = 64 AND label_sha256 NOT GLOB '*[^0-9a-f]*'),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    CHECK ((split = 'upload') = (label_sha256 IS NULL)),
    UNIQUE (dataset_id, split, source_key)
) STRICT;

CREATE INDEX images_blob_split ON images(blob_id, split);

CREATE TRIGGER images_validate_insert BEFORE INSERT ON images
BEGIN
    SELECT CASE WHEN NOT EXISTS (
        SELECT 1 FROM datasets d WHERE d.id = NEW.dataset_id AND d.available = 1
        AND ((d.kind = 'development' AND NEW.split IN ('train', 'valid'))
          OR (d.kind = 'benchmark' AND NEW.split = 'test')
          OR (d.kind = 'uploads' AND NEW.split = 'upload'))
    ) THEN RAISE(ABORT, 'Veri seti ve bölüm uyumsuz.') END;
    SELECT CASE WHEN NEW.split <> 'upload' AND EXISTS (
        SELECT 1 FROM images i WHERE i.blob_id = NEW.blob_id
        AND i.split <> 'upload' AND i.split <> NEW.split
    ) THEN RAISE(ABORT, 'Görüntü içeriği farklı akademik bölümlerde kullanılamaz.') END;
END;

CREATE TRIGGER images_identity_immutable
BEFORE UPDATE OF dataset_id, blob_id, split, source_key ON images
BEGIN
    SELECT RAISE(ABORT, 'Görüntü üyeliği değiştirilemez.');
END;

CREATE TRIGGER datasets_kind_immutable BEFORE UPDATE OF kind, available ON datasets
WHEN EXISTS (SELECT 1 FROM images WHERE dataset_id = OLD.id)
BEGIN
    SELECT RAISE(ABORT, 'Görüntü içeren veri setinin türü veya erişilebilirliği değiştirilemez.');
END;

CREATE TABLE annotations (
    image_id INTEGER NOT NULL REFERENCES images(id) ON DELETE CASCADE,
    ordinal INTEGER NOT NULL CHECK (ordinal >= 0),
    class_id INTEGER NOT NULL REFERENCES classes(id),
    x_center REAL NOT NULL CHECK (x_center BETWEEN 0 AND 1),
    y_center REAL NOT NULL CHECK (y_center BETWEEN 0 AND 1),
    width REAL NOT NULL CHECK (width > 0 AND width <= 1),
    height REAL NOT NULL CHECK (height > 0 AND height <= 1),
    outside_frame INTEGER GENERATED ALWAYS AS (
        x_center - width / 2 < -0.000001 OR x_center + width / 2 > 1.000001
        OR y_center - height / 2 < -0.000001 OR y_center + height / 2 > 1.000001
    ) VIRTUAL,
    PRIMARY KEY (image_id, ordinal)
) STRICT, WITHOUT ROWID;

CREATE TABLE models (
    id INTEGER PRIMARY KEY,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    family TEXT NOT NULL,
    architecture TEXT NOT NULL,
    version TEXT NOT NULL,
    checkpoint_path TEXT NOT NULL CHECK (checkpoint_path <> ''),
    sha256 TEXT NOT NULL UNIQUE CHECK (length(sha256) = 64 AND sha256 NOT GLOB '*[^0-9a-f]*'),
    size_bytes INTEGER NOT NULL CHECK (size_bytes > 0),
    training_dataset_id INTEGER REFERENCES datasets(id),
    training_metadata TEXT NOT NULL CHECK (json_valid(training_metadata)),
    status TEXT NOT NULL CHECK (status IN ('reference', 'experiment', 'candidate', 'retired')),
    registered_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    UNIQUE (family, architecture, version)
) STRICT;

CREATE TABLE model_classes (
    model_id INTEGER NOT NULL REFERENCES models(id),
    class_id INTEGER NOT NULL REFERENCES classes(id),
    output_index INTEGER NOT NULL CHECK (output_index >= 0),
    PRIMARY KEY (model_id, class_id),
    UNIQUE (model_id, output_index)
) STRICT, WITHOUT ROWID;

CREATE TABLE inference_runs (
    id INTEGER PRIMARY KEY,
    image_id INTEGER NOT NULL REFERENCES images(id),
    model_id INTEGER NOT NULL REFERENCES models(id),
    confidence_threshold REAL NOT NULL CHECK (confidence_threshold BETWEEN 0 AND 1),
    settings TEXT NOT NULL CHECK (json_valid(settings)),
    started_at TEXT NOT NULL,
    finished_at TEXT NOT NULL CHECK (finished_at >= started_at),
    duration_ms REAL NOT NULL CHECK (duration_ms >= 0),
    UNIQUE (image_id, model_id, confidence_threshold, settings)
) STRICT;

CREATE INDEX inference_runs_date ON inference_runs(started_at DESC, id DESC);
CREATE INDEX inference_runs_model_date ON inference_runs(model_id, started_at DESC, id DESC);

CREATE TABLE detections (
    run_id INTEGER NOT NULL REFERENCES inference_runs(id) ON DELETE CASCADE,
    ordinal INTEGER NOT NULL CHECK (ordinal >= 0),
    class_id INTEGER NOT NULL REFERENCES classes(id),
    confidence REAL NOT NULL CHECK (confidence BETWEEN 0 AND 1),
    x1 REAL NOT NULL CHECK (x1 >= 0),
    y1 REAL NOT NULL CHECK (y1 >= 0),
    x2 REAL NOT NULL CHECK (x2 >= x1),
    y2 REAL NOT NULL CHECK (y2 >= y1),
    PRIMARY KEY (run_id, ordinal)
) STRICT, WITHOUT ROWID;

CREATE INDEX detections_class_run ON detections(class_id, run_id);

CREATE TRIGGER detections_validate_insert BEFORE INSERT ON detections
BEGIN
    SELECT CASE WHEN NOT EXISTS (
        SELECT 1 FROM inference_runs r JOIN model_classes mc ON mc.model_id = r.model_id
        JOIN images i ON i.id = r.image_id JOIN image_blobs b ON b.id = i.blob_id
        WHERE r.id = NEW.run_id AND mc.class_id = NEW.class_id
          AND NEW.x2 <= b.width AND NEW.y2 <= b.height
    ) THEN RAISE(ABORT, 'Tespit sınıfı veya piksel kutusu geçersiz.') END;
END;

CREATE TABLE evaluations (
    id INTEGER PRIMARY KEY,
    model_id INTEGER NOT NULL REFERENCES models(id),
    dataset_id INTEGER NOT NULL REFERENCES datasets(id),
    kind TEXT NOT NULL CHECK (kind IN ('internal_validation', 'external_development')),
    origin TEXT NOT NULL CHECK (origin IN ('historical', 'measured')),
    evidence_source TEXT NOT NULL,
    evidence_key TEXT NOT NULL,
    evaluated_at TEXT,
    imported_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    parameters TEXT NOT NULL CHECK (json_valid(parameters)),
    timings TEXT CHECK (json_valid(timings)),
    precision REAL CHECK (precision BETWEEN 0 AND 1),
    recall REAL CHECK (recall BETWEEN 0 AND 1),
    map50 REAL CHECK (map50 BETWEEN 0 AND 1),
    map50_95 REAL CHECK (map50_95 BETWEEN 0 AND 1),
    UNIQUE (model_id, dataset_id, origin, evidence_source, evidence_key)
) STRICT;

CREATE INDEX evaluations_dataset_kind ON evaluations(dataset_id, kind, origin);

CREATE TABLE evaluation_class_metrics (
    evaluation_id INTEGER NOT NULL REFERENCES evaluations(id) ON DELETE CASCADE,
    class_id INTEGER NOT NULL REFERENCES classes(id),
    precision REAL CHECK (precision BETWEEN 0 AND 1),
    recall REAL CHECK (recall BETWEEN 0 AND 1),
    map50 REAL CHECK (map50 BETWEEN 0 AND 1),
    map50_95 REAL CHECK (map50_95 BETWEEN 0 AND 1),
    PRIMARY KEY (evaluation_id, class_id)
) STRICT, WITHOUT ROWID;
