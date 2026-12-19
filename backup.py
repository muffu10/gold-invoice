"""Daily encrypted backup of the SQLite database.

Usage:  BACKUP_PASSWORD='long-secret' python backup.py
Env (optional): DB_PATH, BACKUP_DIR (default ~/backups), BACKUP_KEEP (default 30)
Restore: unzip with the password, then replace db.sqlite3 with the extracted file.
"""
import os
import sqlite3
import sys
import tempfile
import time
from pathlib import Path

import pyzipper

BASE = Path(__file__).resolve().parent
DB = Path(os.environ.get("DB_PATH", BASE / "db.sqlite3"))
OUT = Path(os.environ.get("BACKUP_DIR", Path.home() / "backups"))
KEEP = int(os.environ.get("BACKUP_KEEP", "30"))
PASSWORD = os.environ.get("BACKUP_PASSWORD", "")


def main():
    if not PASSWORD:
        sys.exit("Set BACKUP_PASSWORD first.")
    OUT.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / "db.sqlite3"
        src = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
        dst = sqlite3.connect(copy)
        with dst:
            src.backup(dst)  # safe even while the app is running
        src.close()
        dst.close()
        target = OUT / f"invoices-{stamp}.zip"
        with pyzipper.AESZipFile(target, "w", compression=pyzipper.ZIP_DEFLATED, encryption=pyzipper.WZ_AES) as z:
            z.setpassword(PASSWORD.encode())
            z.write(copy, "db.sqlite3")
    for old in sorted(OUT.glob("invoices-*.zip"))[:-KEEP]:
        old.unlink()
    print("Backup written:", target)


if __name__ == "__main__":
    main()
