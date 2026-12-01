"""Göç (migration) çalıştırıcı: db/migrations/*.sql dosyalarını sırayla ve her birini yalnız bir kez uygular.

Katman: veritabanı altyapısı. Veritabanı şeması bu dosyalardan oluşur, elle tablo açılmaz.
Nasıl çalışır: dosya adındaki numara sırayı belirler (0001, 0002...). Uygulanan her dosyanın adı ve SHA-256 özeti
schema_migrations tablosuna yazılır. Daha önce uygulanmış bir dosya sonradan değiştirilirse özet tutmaz ve hata verilir:
canlı veritabanında geçmişi sessizce değiştirmek yerine yeni bir göç eklemek gerekir.
Her dosya tek işlemde (transaction) çalışır: yarıda hata olursa hiçbir tablo yarım kalmaz.

Kullanım: python -m db.migrate [dosya.db yolu] [--status]
Kullanan: api/main.py (uygulama açılırken), testler ve tools/ betikleri.
"""
from __future__ import annotations

import argparse
import hashlib
import sqlite3
from pathlib import Path

# Göç dosyalarının klasörü ve varsayılan veritabanı yolu.
MIGRATIONS_DIR = Path(__file__).resolve().parent / "migrations"
DEFAULT_PATH = Path(__file__).resolve().parents[1] / "data" / "destekol.db"
# Veritabanı başka bir bağlantı tarafından kilitliyse hata vermeden önce kaç milisaniye beklenecek.
BUSY_TIMEOUT_MS = 5000

# Uygulanmış göçlerin kayıt tablosu. İlk çalıştırmada oluşturulur (IF NOT EXISTS).
_VERSION_TABLE = """
CREATE TABLE IF NOT EXISTS schema_migrations (
    version    TEXT PRIMARY KEY,
    checksum   TEXT NOT NULL,
    applied_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
) STRICT
"""


class MigrationError(RuntimeError):
    """Göç uygulanamadığında veya uygulanmış bir göç değiştirildiğinde fırlatılır."""

    pass


def open_connection(path: Path | str) -> sqlite3.Connection:
    """Bağlantının yapılandırıldığı tek yer. SQLite'ta yabancı anahtar denetimi varsayılan olarak KAPALIDIR, burada açılır."""
    # isolation_level=None: işlemi (BEGIN, COMMIT) biz kendimiz yönetiriz, sqlite3 arkadan işlem açmaz.
    # check_same_thread=False: FastAPI bir isteğin bağımlılığını ve işleyicisini farklı iş parçacıklarında çalıştırabilir.
    conn = sqlite3.connect(path, isolation_level=None, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute(f"PRAGMA busy_timeout = {BUSY_TIMEOUT_MS}")
    conn.execute("PRAGMA foreign_keys = ON")
    # WAL kipi: bir yazan işlem sürerken okuyanlar beklemeden çalışır (aynı anda çok istek gelen API için gerekli).
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


def _files() -> list[tuple[str, str, str]]:
    """Göç dosyalarını ada göre sıralı olarak (sürüm, SQL metni, SHA-256 özeti) üçlüleri halinde okur."""
    result = []
    for path in sorted(MIGRATIONS_DIR.glob("*.sql")):
        sql = path.read_text(encoding="utf-8")
        result.append((path.stem, sql, hashlib.sha256(sql.encode()).hexdigest()))
    return result


def pending(conn: sqlite3.Connection) -> list[tuple[str, str, str]]:
    """Henüz uygulanmamış göçleri döndürür. Uygulanmış bir dosyanın özeti değişmişse hata verir."""
    conn.execute(_VERSION_TABLE)
    applied = {row[0]: row[1] for row in conn.execute("SELECT version, checksum FROM schema_migrations")}
    todo = []
    for version, sql, checksum in _files():
        if version not in applied:
            todo.append((version, sql, checksum))
        elif applied[version] != checksum:
            raise MigrationError(f"{version} was edited after it was applied; add a new migration instead.")
    return todo


def migrate(path: Path | str) -> list[str]:
    """Bekleyen bütün göçleri uygular ve uygulananların adlarını döndürür. Veritabanı dosyası yoksa oluşturulur."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = open_connection(path)
    done = []
    try:
        for version, sql, checksum in pending(conn):
            record = f"INSERT INTO schema_migrations (version, checksum) VALUES ('{version}', '{checksum}');"
            try:
                # Dosya başına tek işlem: ifadelerden biri hata verirse hiçbir şey yarım kalmaz (ROLLBACK).
                # Göç kaydı da aynı işlemde yazılır, böylece "uygulandı" kaydı ile gerçek durum hiç ayrışmaz.
                conn.executescript(f"BEGIN IMMEDIATE;\n{sql}\n{record}\nCOMMIT;")
            except sqlite3.Error as exc:
                if conn.in_transaction:
                    conn.rollback()
                raise MigrationError(f"{version}: {exc}") from exc
            done.append(version)
    finally:
        conn.close()
    return done


def main() -> None:
    """Komut satırı girişi: --status ile yalnız bekleyenleri listeler, yoksa uygular."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("path", nargs="?", type=Path, default=DEFAULT_PATH)
    parser.add_argument("--status", action="store_true", help="list pending migrations without applying them")
    args = parser.parse_args()
    if args.status:
        if args.path.exists():
            conn = open_connection(args.path)
            names = [version for version, _, _ in pending(conn)]
            conn.close()
        else:
            names = [version for version, _, _ in _files()]
        print("\n".join(names) if names else "up to date")
        return
    done = migrate(args.path)
    print(f"{args.path}: " + (", ".join(done) if done else "up to date"))


if __name__ == "__main__":
    main()
