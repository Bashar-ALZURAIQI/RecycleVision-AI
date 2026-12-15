from contextlib import contextmanager
from datetime import UTC, datetime
import json
import os
from pathlib import Path
import sqlite3


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB = ROOT / "data" / "seed" / "recyclevision_demo.sqlite3"
APP_ID = 0x52564953
SCHEMA_VERSION = 1


def local_path(path, root=ROOT):
    """Bağları izlemeden önce yolun her bileşenini denetler."""
    root = Path(root).absolute()
    path = Path(os.path.abspath(root / path))
    if not path.is_relative_to(root):
        raise ValueError("Yol, çalışma alanının dışında.")
    current = root
    for part in (None, *path.relative_to(root).parts):
        if part is not None:
            current /= part
        try:
            info = current.lstat()
        except FileNotFoundError:
            break
        if current.is_symlink() or getattr(info, "st_file_attributes", 0) & 0x400:
            raise ValueError(f"Bağ veya yeniden ayrıştırma noktası kullanılamaz: {current}")
    return path


def db_path():
    return local_path(os.environ.get("RECYCLEVISION_DB", DEFAULT_DB))


def json_text(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False)


def utc_now():
    return datetime.now(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")


@contextmanager
def connection(path, *, readonly=False):
    path = local_path(path)
    for suffix in ("-journal", "-wal", "-shm"):
        local_path(str(path) + suffix)
    if not readonly:
        path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(
        f"{path.as_uri()}?mode=ro" if readonly else path,
        uri=readonly, timeout=15, isolation_level=None,
    )
    try:
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA temp_store = MEMORY")
        if readonly:
            conn.execute("PRAGMA query_only = ON")
        yield conn
    finally:
        conn.close()


@contextmanager
def transaction(conn):
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield
        conn.commit()
    except BaseException:
        conn.rollback()
        raise


def initialize(path):
    with connection(path) as conn:
        version = conn.execute("PRAGMA user_version").fetchone()[0]
        app_id = conn.execute("PRAGMA application_id").fetchone()[0]
        if (version, app_id) == (SCHEMA_VERSION, APP_ID):
            return
        with transaction(conn):
            version = conn.execute("PRAGMA user_version").fetchone()[0]
            app_id = conn.execute("PRAGMA application_id").fetchone()[0]
            if (version, app_id) == (SCHEMA_VERSION, APP_ID):
                return
            if version or app_id or conn.execute("SELECT 1 FROM sqlite_schema").fetchone():
                raise ValueError("Dosyanın SQLite uygulama kimliği veya şema sürümü desteklenmiyor.")
            script = local_path("database/schema.sql").read_text(encoding="utf-8")
            statement = ""
            for line in script.splitlines(keepends=True):
                statement += line
                if sqlite3.complete_statement(statement):
                    conn.execute(statement)
                    statement = ""
            if statement.strip():
                raise ValueError("SQLite şeması tamamlanmamış bir ifade içeriyor.")
            conn.execute(f"PRAGMA application_id = {APP_ID}")
            conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")


def ensure_dataset(conn, code, name, kind, source_path=None, available=1):
    conn.execute(
        """INSERT INTO datasets(code, name, kind, source_path, available)
           VALUES (?, ?, ?, ?, ?) ON CONFLICT(code) DO NOTHING""",
        (code, name, kind, source_path, available),
    )
    row = conn.execute("SELECT * FROM datasets WHERE code = ?", (code,)).fetchone()
    if (row["kind"], row["source_path"], row["available"]) != (kind, source_path, available):
        raise ValueError(f"Veri seti kaydı kaynakla uyuşmuyor: {code}")
    return row["id"]
