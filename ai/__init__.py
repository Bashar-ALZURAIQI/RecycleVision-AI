"""RecycleVision AI çevrim içi akademik demo paketi.

Ultralytics ve Matplotlib gibi bileşenlerin kullanıcı ana dizinine veya
internete yazmasını önlemek için çalışma zamanı dizinleri burada ayarlanır.
"""

from __future__ import annotations

import os
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / ".runtime"

# Model veya yazı tipi indirmeye çalışmadan yerel ağırlıklarla çalış.
os.environ.setdefault("YOLO_OFFLINE", "1")
os.environ.setdefault("YOLO_CONFIG_DIR", str(RUNTIME / "ultralytics"))
os.environ.setdefault("MPLCONFIGDIR", str(RUNTIME / "matplotlib"))
os.environ.setdefault("TORCH_HOME", str(RUNTIME / "torch"))

for directory in (RUNTIME, RUNTIME / "ultralytics", RUNTIME / "matplotlib", RUNTIME / "torch"):
    try:
        directory.mkdir(parents=True, exist_ok=True)
    except OSError:
        # Salt okunur bir dosya sisteminde Ultralytics kendi varsayılanını kullanır.
        break
