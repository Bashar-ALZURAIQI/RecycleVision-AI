"""Değişmez demo veritabanından oturuma özel yazılabilir SQLite kopyası üretir.

Seed dosyası Git ile taşınır ve hiçbir zaman yazılmaz. Her ziyaretçi oturumu
kendi geçici kopyasında çalışır; böylece yüklemeler ve çıkarım geçmişi diğer
ziyaretçilerden ayrılır. Streamlit Community Cloud dosya sistemi kalıcı
değildir; bu kopyalar uygulama yeniden başladığında kaybolur.
"""

from __future__ import annotations

import os
import re
import shutil
import threading
import time
from pathlib import Path

from database.core import ROOT, initialize, local_path


SEED_DB = ROOT / "data" / "seed" / "recyclevision_demo.sqlite3"
SESSION_DIR = ROOT / ".runtime" / "sessions"
_SESSION_TOKEN = re.compile(r"^[0-9a-f]{32}$")
_COPY_LOCK = threading.Lock()


def seed_path() -> Path:
    """Salt okunur seed veritabanının denetlenmiş yolunu döndürür."""

    return local_path(SEED_DB)


def session_path(token: str) -> Path:
    """Oturum anahtarına ait yazılabilir kopyayı hazırlar ve döndürür."""

    override = os.environ.get("RECYCLEVISION_DB")
    if override:
        path = local_path(override)
        initialize(path)
        return path

    if not _SESSION_TOKEN.fullmatch(token or ""):
        raise ValueError("Oturum anahtarı geçersiz.")

    target = SESSION_DIR / f"{token}.sqlite3"
    with _COPY_LOCK:
        if not target.is_file():
            source = seed_path()
            if not source.is_file():
                raise FileNotFoundError(
                    "Demo veritabanı bulunamadı: data/seed/recyclevision_demo.sqlite3"
                )
            SESSION_DIR.mkdir(parents=True, exist_ok=True)
            temporary = target.with_name(target.name + ".tmp")
            shutil.copy2(source, temporary)
            os.replace(temporary, target)
    path = local_path(target)
    initialize(path)
    return path


def reset_session(token: str) -> None:
    """Oturumun geçici veritabanını siler; bir sonraki istekte yeniden üretilir."""

    if os.environ.get("RECYCLEVISION_DB"):
        return
    if not _SESSION_TOKEN.fullmatch(token or ""):
        return
    target = SESSION_DIR / f"{token}.sqlite3"
    for suffix in ("", "-journal", "-wal", "-shm", ".tmp"):
        try:
            (target.with_name(target.name + suffix)).unlink()
        except FileNotFoundError:
            pass


def cleanup_stale(max_age_seconds: int = 7 * 24 * 3600) -> None:
    """Çok eski oturum kopyalarını temizler; etkin oturumlara dokunmaz."""

    if not SESSION_DIR.is_dir():
        return
    now = time.time()
    for path in SESSION_DIR.glob("*.sqlite3"):
        try:
            if now - path.stat().st_mtime > max_age_seconds:
                path.unlink()
        except FileNotFoundError:
            continue
