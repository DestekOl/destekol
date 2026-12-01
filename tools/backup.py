"""Canlı veritabanının ve fotoğrafların tarihli yedeğini alır, en yeni KEEP tanesini tutar.

SQLite'ın kendi yedekleme arayüzü kullanılır: sunucu çalışırken bile tutarlı kopya çıkar (dosyayı kopyalamak çıkarmaz).
Kullanım: python -m tools.backup <yedek klasörü>   (DATABASE_PATH ve UPLOAD_DIR ortam değişkenlerini okur)
"""
from __future__ import annotations

import os
import shutil
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

KEEP = 14


def main() -> None:
    """Yedeği alır, eskileri siler."""
    root = Path(sys.argv[1])
    target = root / datetime.now().strftime("%Y-%m-%d_%H%M%S")
    target.mkdir(parents=True)
    source = sqlite3.connect(os.environ["DATABASE_PATH"])
    copy = sqlite3.connect(target / "destekol.db")
    source.backup(copy)
    copy.close()
    source.close()
    uploads = Path(os.environ["UPLOAD_DIR"])
    if uploads.exists():
        shutil.make_archive(str(target / "uploads"), "zip", uploads)
    # Yalnız bu betiğin adlandırdığı (tarih biçimli) klasörler silinir.
    for old in sorted(root.glob("????-??-??_??????"))[:-KEEP]:
        shutil.rmtree(old)
    print(target)


if __name__ == "__main__":
    main()
