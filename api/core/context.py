from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from api.config.settings import Settings
from api.core.outbox import Mailer, SmsSender
from api.core.ratelimit import FailureLimiter


@dataclass
class Services:
    """Process-wide collaborators, built once in create_app and injected everywhere."""

    settings: Settings
    mailer: Mailer
    sms: SmsSender
    login_limiter: FailureLimiter
    handover_limiter: FailureLimiter


@dataclass
class Ctx:
    """Everything one request needs: its own connection, the shared services and the caller's address."""

    conn: sqlite3.Connection
    services: Services
    ip: str | None = None

    @property
    def settings(self) -> Settings:
        return self.services.settings
