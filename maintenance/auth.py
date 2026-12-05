"""Panelin kendi yerel girişi: parola dosyası (scrypt özeti, 0600) ve bellek içi oturumlar (boşta zaman aşımı, CSRF)."""
from __future__ import annotations

import os
import secrets
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from api.core.security import hash_password, verify_password
from maintenance.config import PASSWORD_FILE_NAME, PanelConfigError

MAX_SESSIONS = 200


class PasswordStore:
    """Parolanın özetini tek bir dosyada tutar. Varsayılan parola yoktur: dosya yoksa panel kapalıdır."""

    def __init__(self, path: Path, min_length: int) -> None:
        """Dosya yolu ve en kısa parola uzunluğu."""
        self.path, self.min_length = path, min_length

    @classmethod
    def beside(cls, state_dir: Path, min_length: int) -> "PasswordStore":
        """Parola dosyası güncelleyicinin durum klasöründe durur (data/live/updates/maintenance.pass)."""
        return cls(state_dir / PASSWORD_FILE_NAME, min_length)

    def exists(self) -> bool:
        """Parola ayarlanmış mı?"""
        return self.path.is_file() and bool(self.path.read_text(encoding="utf-8").strip())

    def set(self, password: str) -> None:
        """Parolayı özetleyip dosyaya yazar (Linux'ta 0600, önce geçici dosya sonra yer değiştirme)."""
        if len(password) < self.min_length:
            raise PanelConfigError(f"Password must be at least {self.min_length} characters.")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_name(self.path.name + ".tmp")
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(hash_password(password) + "\n")
        os.replace(tmp, self.path)
        if os.name != "nt":
            os.chmod(self.path, 0o600)

    def verify(self, password: str) -> bool:
        """Girilen parola dosyadaki özetle uyuşuyor mu?"""
        if not self.exists():
            return False
        return verify_password(password, self.path.read_text(encoding="utf-8").strip())


@dataclass
class Session:
    """Tek oturum: kimlik doğrulandı mı, CSRF belirteci, son etkinlik, bir sonraki sayfada gösterilecek ileti."""

    id: str
    csrf: str
    authed: bool = False
    last_seen: float = 0.0
    flash: list[str] = field(default_factory=list)


class SessionStore:
    """Bellek içi oturumlar. Panel yeniden başlayınca herkes çıkış yapmış olur."""

    def __init__(self, idle_seconds: float, clock: Callable[[], float] = time.monotonic) -> None:
        """Boşta kalma süresi (saniye) ve (testlerde değiştirilebilen) saat."""
        self.idle, self.clock = idle_seconds, clock
        self._items: dict[str, Session] = {}
        self._lock = threading.Lock()

    def _prune(self) -> None:
        """Süresi dolanları atar; çok dolarsa en eskileri düşürür."""
        now = self.clock()
        for key in [k for k, s in self._items.items() if now - s.last_seen > self.idle]:
            del self._items[key]
        while len(self._items) >= MAX_SESSIONS:
            del self._items[min(self._items, key=lambda k: self._items[k].last_seen)]

    def create(self, authed: bool = False) -> Session:
        """Yeni oturum (yeni kimlik ve yeni CSRF belirteci)."""
        with self._lock:
            self._prune()
            session = Session(secrets.token_urlsafe(32), secrets.token_urlsafe(32), authed, self.clock())
            self._items[session.id] = session
            return session

    def get(self, session_id: str | None) -> Session | None:
        """Geçerli oturumu döner ve boşta sayacını sıfırlar; süresi dolmuşsa siler."""
        if not session_id:
            return None
        with self._lock:
            session = self._items.get(session_id)
            if session is None:
                return None
            if self.clock() - session.last_seen > self.idle:
                del self._items[session_id]
                return None
            session.last_seen = self.clock()
            return session

    def destroy(self, session_id: str | None) -> None:
        """Oturumu siler."""
        with self._lock:
            self._items.pop(session_id or "", None)
