"""Güncelleme, yedek ve geri yükleme işleri: tools/updater.py ve tools/backup.py işlevlerini panele bağlar.

updater modülü her çağrıda öznitelik olarak okunur (updater.check(...)): testler taklit koyabilsin diye.
updater'ın alt çizgili yardımcıları (_backup_database, _restore_database, _run, _health) bilerek yeniden kullanılır:
yedek/geri yükleme/yeniden başlatma mantığı tek yerde kalsın, panel ikinci bir kopya yazmasın.
"""
from __future__ import annotations

import re
import threading
from pathlib import Path

from tools import updater

BACKUP_NAME = re.compile(r"^\d{4}-\d{2}-\d{2}_\d{6}$")
LOG_TAIL_LINES = 40


def safe_status(cfg: updater.Config) -> dict:
    """updater.status(); git okunamazsa (depo değil, git yok) panel düşmesin, hata alanıyla boş durum döner."""
    try:
        return updater.status(cfg)
    except Exception as exc:
        return {"commit": "", "branch": cfg.branch, "schedule": cfg.schedule, "service": cfg.service, "running": False,
                "last_run": None, "error": str(exc)}


class UpdateJob:
    """Arka planda tek güncelleme çalıştırır; durum sayfa yenilemesiyle okunur."""

    def __init__(self) -> None:
        """Boş durum."""
        self._lock = threading.Lock()
        self._thread: threading.Thread | None = None
        self.result: dict | None = None
        self.error: str | None = None
        self.last_check: dict | None = None
        self.last_check_error: str | None = None

    @property
    def running(self) -> bool:
        """Bu süreçte bir güncelleme iş parçacığı sürüyor mu?"""
        return self._thread is not None and self._thread.is_alive()

    def start(self, cfg: updater.Config) -> bool:
        """Güncellemeyi başlatır. Zaten sürüyorsa (bu süreçte ya da zamanlayıcıdan, dosya kilidiyle) False döner."""
        with self._lock:
            if self.running or safe_status(cfg).get("running"):
                return False
            self.result = self.error = None
            self._thread = threading.Thread(target=self._run, args=(cfg,), daemon=True, name="panel-update")
            self._thread.start()
            return True

    def _run(self, cfg: updater.Config) -> None:
        """İş parçacığı gövdesi: updater.apply çağrısı ve sonucu saklama."""
        try:
            self.result = updater.apply(cfg, trigger="panel")
        except Exception as exc:  # panel çökmesin; hata sayfada gösterilir
            self.error = str(exc)

    def check(self, cfg: updater.Config) -> None:
        """Güncelleme denetler ve sonucu ya da hatayı saklar."""
        try:
            self.last_check, self.last_check_error = updater.check(cfg), None
        except Exception as exc:
            self.last_check, self.last_check_error = None, str(exc)


def log_tail(path: Path, lines: int = LOG_TAIL_LINES) -> list[str]:
    """Metin dosyasının son satırları (yoksa boş)."""
    if not path.is_file():
        return []
    return path.read_text(encoding="utf-8", errors="replace").splitlines()[-lines:]


def list_backups(cfg: updater.Config) -> list[dict]:
    """Yedek klasörleri, en yeni önce: ad, veritabanı ve fotoğraf arşivi boyutları."""
    if not cfg.backup_dir.is_dir():
        return []
    rows = []
    for folder in sorted((p for p in cfg.backup_dir.iterdir() if p.is_dir() and BACKUP_NAME.match(p.name)), reverse=True):
        db_file, zip_file = folder / "destekol.db", folder / "uploads.zip"
        rows.append({"name": folder.name, "db_bytes": db_file.stat().st_size if db_file.is_file() else None,
                     "uploads_bytes": zip_file.stat().st_size if zip_file.is_file() else None})
    return rows


def take_backup(cfg: updater.Config) -> str:
    """tools/backup.py ile yedek alır, yedek adını döner (hata updater.StepFailed)."""
    return updater._backup_database(cfg).name


def restore_backup(cfg: updater.Config, name: str) -> tuple[str, str | None]:
    """Yedeği canlı veritabanına yükler: kilit -> önce yeni güvenlik yedeği -> geri yükle -> API'yi yeniden başlat -> sağlık.

    (güvenlik yedeği adı, hata metni) döner; hata varsa geri yükleme yarım kalmış olabilir ve güvenlik yedeği kurtarma
    yoludur. Kilit başkasındaysa updater.Busy fırlar. Fotoğraf dosyalarına dokunulmaz (yalnız eklenirler).
    """
    source = cfg.backup_dir / name
    if not BACKUP_NAME.match(name) or not (source / "destekol.db").is_file():
        raise FileNotFoundError(name)
    with updater.Lock(cfg.lock_file):
        safety = updater._backup_database(cfg).name
        try:
            updater._restore_database(cfg, source)
            updater._run(cfg, updater._expand(cfg, cfg.restart_cmd))
            updater._health(cfg)
        except Exception as exc:
            return safety, str(exc)
    return safety, None
