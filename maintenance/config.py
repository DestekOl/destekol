"""Bakım paneli ayarları: adres, port, oturum süresi. deploy/update.env içindeki MAINTENANCE_* anahtarlarından okunur."""
from __future__ import annotations

import ipaddress
import os
from dataclasses import dataclass
from pathlib import Path

from tools import updater

PASSWORD_FILE_NAME = "maintenance.pass"


class PanelConfigError(RuntimeError):
    """Panel güvensiz veya bozuk ayarla açılmaz."""


@dataclass(frozen=True)
class PanelConfig:
    """Panelin çalışma ayarları."""

    host: str = "127.0.0.1"
    port: int = 8091
    idle_minutes: int = 15
    login_max_failures: int = 5
    login_window_seconds: int = 300
    min_password_length: int = 10


def is_loopback(host: str | None) -> bool:
    """Adres literal bir loopback IP'si mi (127.0.0.0/8, ::1, ::ffff:127.x)? Ad çözümlemesi yapılmaz."""
    if not host:
        return False
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return False
    mapped = getattr(address, "ipv4_mapped", None)
    return (mapped or address).is_loopback


def check_bind_host(host: str) -> None:
    """Dinleme adresi loopback değilse PanelConfigError: panel hiçbir koşulda ağa açılmaz."""
    if host != "localhost" and not is_loopback(host):
        raise PanelConfigError(f"MAINTENANCE_HOST must be a loopback address, got {host!r}.")


def env_path() -> Path:
    """update.env yolu (updater ile aynı kural)."""
    return Path(os.environ.get("DESTEKOL_UPDATE_ENV") or updater.DEFAULT_CONFIG)


def load_panel_config(path: Path | None = None) -> PanelConfig:
    """update.env'deki MAINTENANCE_HOST / MAINTENANCE_PORT / MAINTENANCE_IDLE_MINUTES değerlerini okur ve doğrular."""
    path = path or env_path()
    values = updater.read_env_file(path) if path.exists() else {}
    base = PanelConfig()
    config = PanelConfig(
        host=values.get("MAINTENANCE_HOST") or base.host,
        port=int(values.get("MAINTENANCE_PORT") or base.port),
        idle_minutes=int(values.get("MAINTENANCE_IDLE_MINUTES") or base.idle_minutes),
    )
    check_bind_host(config.host)
    return config
