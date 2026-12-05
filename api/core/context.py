"""İstek bağlamı: bir isteğin ihtiyaç duyduğu her şeyi tek nesnede toplar.

Katman: çekirdek. Servis fonksiyonları ilk parametre olarak Ctx alır, böylece bağlantı ve ayarlar tek tek
taşınmaz. Ctx her istekte routers/deps.py tarafından oluşturulur.
"""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from api.config.settings import Settings
from api.core.outbox import Mailer, SmsSender
from api.core.ratelimit import FailureLimiter


@dataclass
class Services:
    """Süreç boyunca ortak kullanılan nesneler: create_app içinde bir kez kurulur ve her yere verilir."""

    settings: Settings
    mailer: Mailer
    sms: SmsSender
    login_limiter: FailureLimiter
    handover_limiter: FailureLimiter
    # İstemci hata raporlarını adres başına sınırlar (her kabul edilen rapor bir "hata" sayılır).
    client_error_limiter: FailureLimiter


@dataclass
class Ctx:
    """Bir isteğin ihtiyacı olan her şey: kendine ait bağlantı, ortak servisler ve çağıranın IP adresi.

    Bağlantı istek başına açılır ve istek bitince kapanır. Bağlantıların ortak kullanılmaması, bir isteğin
    yarım kalmış işleminin başka isteği etkilemesini önler.
    """

    conn: sqlite3.Connection
    services: Services
    ip: str | None = None

    @property
    def settings(self) -> Settings:
        """Ayarlara kısa yoldan erişim (ctx.settings)."""
        return self.services.settings
