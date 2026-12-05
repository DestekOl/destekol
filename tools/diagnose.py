"""Sunucu teşhis raporu: sürüm, git, göçler, fotoğraf dosyaları, disk ve son hata günlükleri tek yerde.

Kullanım: python -m tools.diagnose [--json] [--tail 20]
Ayarlar sunucunun kendi .env/ortam değişkenlerinden okunur (DATABASE_PATH, UPLOAD_DIR, LOG_DIR). Yalnız okur, hiçbir şeyi değiştirmez.
collect() ve render() başka araçlar (bakım paneli) tarafından da içe aktarılabilir.
"""
from __future__ import annotations

import argparse
import json
import platform
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

from api.config.settings import ROOT, Settings, load_settings
from db.migrate import MIGRATIONS_DIR

LOG_FILES = ("error.log", "client-errors.log")
MISSING_LIMIT = 20


def _git(*args: str) -> str | None:
    """Git komutunun çıktısı; git yoksa veya depo değilse None."""
    try:
        done = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout.strip() if done.returncode == 0 else None


def git_info() -> dict:
    """Commit, dal ve çalışma ağacı kirli mi (yerelde değiştirilmiş dosya var mı)."""
    status = _git("status", "--porcelain")
    return {"commit": _git("rev-parse", "--short", "HEAD"), "branch": _git("rev-parse", "--abbrev-ref", "HEAD"),
            "dirty": None if status is None else bool(status)}


def migration_info(db_path: Path) -> dict:
    """Uygulanmış ve bekleyen göçler. Veritabanı yoksa hepsi bekliyor sayılır. db.migrate'in dosya listesini kullanır."""
    available = sorted(path.stem for path in MIGRATIONS_DIR.glob("*.sql"))
    applied: list[str] = []
    if db_path.exists():
        conn = sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True)
        try:
            applied = sorted(row[0] for row in conn.execute("SELECT version FROM schema_migrations"))
        except sqlite3.Error:
            pass
        finally:
            conn.close()
    return {"applied": applied, "available": available, "pending": [name for name in available if name not in applied]}


def photo_info(db_path: Path, upload_dir: Path) -> dict:
    """Fotoğraflı ilan ve profil resmi sayısı, bunların kaçının dosyası diskte var, ilk 20 eksik dosya."""
    result = {"listings_with_photo": 0, "files_present": 0, "missing": [], "missing_total": 0,
              "avatars": 0, "avatars_present": 0}
    if not db_path.exists():
        return result
    conn = sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True)
    try:
        rows = conn.execute("SELECT id, photo_path FROM listings WHERE photo_path IS NOT NULL").fetchall()
        avatars = conn.execute("SELECT avatar_path FROM users WHERE avatar_path IS NOT NULL").fetchall()
    except sqlite3.Error:
        return result
    finally:
        conn.close()
    result["listings_with_photo"] = len(rows)
    for listing_id, path in rows:
        if (upload_dir / path).is_file():
            result["files_present"] += 1
        else:
            result["missing_total"] += 1
            if len(result["missing"]) < MISSING_LIMIT:
                result["missing"].append({"listing_id": listing_id, "photo_path": path})
    result["avatars"] = len(avatars)
    result["avatars_present"] = sum(1 for (path,) in avatars if (upload_dir / path).is_file())
    return result


def disk_info(upload_dir: Path, db_path: Path) -> dict:
    """Yükleme klasörünün toplam boyutu ve veritabanının bulunduğu diskte boş yer."""
    size = sum(f.stat().st_size for f in upload_dir.rglob("*") if f.is_file()) if upload_dir.exists() else 0
    probe = db_path.parent if db_path.parent.exists() else ROOT
    free = shutil.disk_usage(probe)
    return {"upload_bytes": size, "free_bytes": free.free, "total_bytes": free.total}


def log_tails(logs_dir: Path, tail: int) -> dict[str, list[str]]:
    """Hata günlüklerinin son `tail` satırı (dosya yoksa boş liste)."""
    result = {}
    for name in LOG_FILES:
        path = logs_dir / name
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines() if path.exists() else []
        result[name] = lines[-tail:] if tail > 0 else []
    return result


def collect(settings: Settings, tail: int = 20) -> dict:
    """Bütün bölümleri tek sözlükte toplar (JSON'a çevrilebilir)."""
    return {
        "app": {"name": settings.app_name, "version": settings.app_version, "env": settings.app_env,
                "python": platform.python_version(), **git_info()},
        "paths": {"database": str(settings.database_path), "uploads": str(settings.upload_dir),
                  "logs": str(settings.logs_dir)},
        "migrations": migration_info(settings.database_path),
        "photos": photo_info(settings.database_path, settings.upload_dir),
        "disk": disk_info(settings.upload_dir, settings.database_path),
        "logs": log_tails(settings.logs_dir, tail),
    }


def _mb(value: int) -> str:
    """Bayt sayısını okunur MB metnine çevirir."""
    return f"{value / (1024 * 1024):.1f} MB"


def render(report: dict) -> str:
    """Raporu düz metne çevirir."""
    app, paths, mig = report["app"], report["paths"], report["migrations"]
    photos, disk = report["photos"], report["disk"]
    dirty = {True: "dirty (uncommitted changes)", False: "clean", None: "unknown"}[app["dirty"]]
    lines = [
        f"App: {app['name']} {app['version']} ({app['env']}), Python {app['python']}",
        f"Git: {app['commit']} on {app['branch']}, working tree {dirty}",
        f"Database: {paths['database']}", f"Uploads: {paths['uploads']}", f"Logs: {paths['logs']}",
        f"Migrations: {len(mig['applied'])} applied, {len(mig['pending'])} pending"
        + (f" ({', '.join(mig['pending'])})" if mig["pending"] else ""),
        f"Listing photos: {photos['listings_with_photo']} in database, {photos['files_present']} files on disk, "
        f"{photos['missing_total']} missing",
    ]
    if photos["missing"]:
        lines.append("Missing files (first %d):" % MISSING_LIMIT)
        lines += [f"  listing {row['listing_id']}: {row['photo_path']}" for row in photos["missing"]]
    lines += [f"Avatars: {photos['avatars']} in database, {photos['avatars_present']} files on disk",
              f"Uploads size: {_mb(disk['upload_bytes'])}; disk free: {_mb(disk['free_bytes'])} of {_mb(disk['total_bytes'])}"]
    for name, rows in report["logs"].items():
        lines.append(f"--- last lines of {name} ---")
        lines += rows or ["(empty or missing)"]
    return "\n".join(lines)


def main() -> None:
    """Komut satırı girişi."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--json", action="store_true", help="print the report as JSON")
    parser.add_argument("--tail", type=int, default=20, help="log lines to show per file (default 20)")
    args = parser.parse_args()
    report = collect(load_settings(), args.tail)
    print(json.dumps(report, indent=2, ensure_ascii=False) if args.json else render(report))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
