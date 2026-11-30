"""Central runtime settings. Every tunable value lives here; other modules never read os.environ."""
from __future__ import annotations

import os
from dataclasses import dataclass, replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data"
MIN_SECRET_LENGTH = 32


class SettingsError(RuntimeError):
    pass


@dataclass(frozen=True)
class Settings:
    # "production" is the default on purpose: forgetting .env must not switch the development shortcuts on.
    app_env: str = "production"
    app_name: str = "Destekol API"
    app_version: str = "1.0.0"
    database_path: Path = DATA_DIR / "destekol.db"
    upload_dir: Path = DATA_DIR / "uploads"
    secret_key: str = ""
    # Separate from secret_key so that rotating sessions does not break T.C. uniqueness.
    identity_pepper: str = ""
    cors_origins: tuple[str, ...] = ()

    # Outgoing mail; without smtp_host the local environment writes mails to the log.
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = ""

    # Auth
    token_ttl_minutes: int = 60 * 24 * 7
    login_max_failures: int = 8
    login_window_seconds: int = 300

    # One-time codes (e-mail, SMS, .edu mail, password reset)
    code_length: int = 6
    code_ttl_minutes: int = 10
    code_max_attempts: int = 5
    code_resend_seconds: int = 60
    edu_suffixes: tuple[str, ...] = (".edu.tr", ".edu")
    # Without these an account can browse but cannot post or request.
    required_verifications: tuple[str, ...] = ("email", "phone")

    # Weekly quota: NEED listings + requests that ask for an item, rolling window.
    quota_window_days: int = 7
    weekly_quota_basic: int = 3
    weekly_quota_identity: int = 6

    # Listings
    review_required: bool = True
    listing_ttl_days: int = 30
    perishable_ttl_hours: int = 48
    min_lifetime_minutes: int = 30
    max_open_listings: int = 15
    max_tags_per_listing: int = 12
    # Public coordinates are rounded so a listing never reveals a home address (~1 km).
    public_coord_decimals: int = 2
    max_upload_bytes: int = 3 * 1024 * 1024

    # Requests / handover
    max_pending_per_listing: int = 20
    handover_max_failures: int = 5
    handover_window_seconds: int = 300
    safe_point_suggestions: int = 4
    no_show_grace_minutes: int = 30

    # Different reporters after which a user is flagged at the top of the admin queue.
    report_flag_threshold: int = 3

    maintenance_interval_seconds: int = 60

    # Default map centre (Sivas)
    default_lat: float = 39.7505
    default_lon: float = 37.0150
    default_radius_km: float = 25.0

    @property
    def is_local(self) -> bool:
        return self.app_env == "local"


def _load_dotenv(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.exists():
        return values
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def _csv(value: str) -> tuple[str, ...]:
    return tuple(part.strip() for part in value.split(",") if part.strip())


def load_settings() -> Settings:
    env = {**_load_dotenv(ROOT / ".env"), **os.environ}
    base = Settings()
    settings = replace(
        base,
        app_env=env.get("APP_ENV", base.app_env),
        database_path=Path(env.get("DATABASE_PATH") or base.database_path),
        upload_dir=Path(env.get("UPLOAD_DIR") or base.upload_dir),
        secret_key=env.get("SECRET_KEY", ""),
        identity_pepper=env.get("IDENTITY_PEPPER", ""),
        cors_origins=_csv(env.get("CORS_ORIGINS", "")),
        smtp_host=env.get("SMTP_HOST", ""),
        smtp_port=int(env.get("SMTP_PORT") or base.smtp_port),
        smtp_user=env.get("SMTP_USER", ""),
        smtp_password=env.get("SMTP_PASSWORD", ""),
        smtp_from=env.get("SMTP_FROM", ""),
        required_verifications=_csv(env.get("REQUIRED_VERIFICATIONS", ",".join(base.required_verifications))),
        review_required=env.get("REVIEW_REQUIRED", "true").lower() != "false",
    )
    validate(settings)
    return settings


def validate(settings: Settings) -> None:
    """Refuses to start with a configuration that would be unsafe or unusable."""
    for name in ("secret_key", "identity_pepper"):
        if len(getattr(settings, name)) < MIN_SECRET_LENGTH:
            raise SettingsError(f"{name.upper()} must be at least {MIN_SECRET_LENGTH} characters (see .env.example).")
    if settings.is_local:
        return
    if not settings.smtp_host or not settings.smtp_from:
        raise SettingsError("SMTP_HOST and SMTP_FROM are required when APP_ENV is not 'local'.")
    if "phone" in settings.required_verifications:
        raise SettingsError("No SMS provider is connected; set REQUIRED_VERIFICATIONS=email outside 'local'.")
