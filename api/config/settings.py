"""Merkezi çalışma ayarları: ayarlanabilir her değer burada durur, diğer modüller os.environ okumaz.

Katman: yapılandırma. Değerler önce .env dosyasından, sonra ortam değişkenlerinden okunur (ortam değişkeni
kazanır). Bu modülü create_app ile servisler ve router'lar kullanır. Güvensiz bir yapılandırma varsa
uygulama açılmayı reddeder (validate).
"""
from __future__ import annotations

import os
from dataclasses import dataclass, replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data"
MIN_SECRET_LENGTH = 32


class SettingsError(RuntimeError):
    """Ayar eksik veya güvensiz olduğunda fırlatılır, uygulama açılmaz."""

    pass


@dataclass(frozen=True)
class Settings:
    """Değiştirilemez (frozen) ayar kümesi: çalışırken kimse bir ayarı sessizce değiştiremez."""

    # Varsayılan bilerek "production": .env unutulursa geliştirme kısayolları (açık /docs, ekranda dönen kod) açılmasın.
    app_env: str = "production"
    app_name: str = "Destekol API"
    app_version: str = "1.0.0"
    database_path: Path = DATA_DIR / "destekol.db"
    upload_dir: Path = DATA_DIR / "uploads"
    # Derlenmiş web uygulaması. Klasörde index.html varsa API ile aynı adresten sunulur. web_dist depoda tutulur:
    # sunucuda Flutter yoktur, yeni arayüz git pull ile gelir (app/tool/build_web.ps1 üretir).
    web_dir: Path = ROOT / "web_dist"
    # Günlük klasörü (LOG_DIR). Boşsa veritabanının yanındaki "logs" klasörü kullanılır (canlıda data/live/logs).
    log_dir: Path | None = None
    secret_key: str = ""
    # Oturum imza anahtarından ayrıdır: oturum anahtarı yenilenirse T.C. özetleri değişmez, tekillik bozulmaz.
    identity_pepper: str = ""
    # Web uygulamasının çalıştığı adresler (CORS izin listesi).
    cors_origins: tuple[str, ...] = ()

    # Giden mail ayarları. smtp_host boşsa local ortamda mailler log'a yazılır.
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = ""

    # Kimlik doğrulama
    # Oturum anahtarının ömrü: 7 gün.
    token_ttl_minutes: int = 60 * 24 * 7
    # Aynı anahtar için pencere içinde en çok bu kadar başarısız giriş, sonra geçici kilit (kaba kuvveti yavaşlatır).
    login_max_failures: int = 8
    login_window_seconds: int = 300

    # Tek kullanımlık kodlar (e-posta, SMS, .edu e-posta, parola sıfırlama)
    # Kod uzunluğu, geçerlilik süresi, kod başına yanlış deneme hakkı ve yeniden gönderme bekleme süresi.
    code_length: int = 6
    code_ttl_minutes: int = 10
    code_max_attempts: int = 5
    code_resend_seconds: int = 60
    # Öğrenci sayılan e-posta uzantıları.
    edu_suffixes: tuple[str, ...] = (".edu.tr", ".edu")
    # Bunlar tamamlanmadan hesap gezebilir ama ilan açamaz, talep gönderemez.
    required_verifications: tuple[str, ...] = ("email", "phone")

    # Haftalık kota: ihtiyaç ilanları ile eşya isteyen talepler birlikte sayılır, pencere kayan 7 gündür.
    # Kimliği onaylı kişi daha yüksek kota alır (güvenilir hesap ödüllendirilir).
    quota_window_days: int = 7
    weekly_quota_basic: int = 3
    weekly_quota_identity: int = 6

    # İlanlar
    # True ise yeni ilan yönetici onaylayana kadar yayına girmez.
    review_required: bool = True
    # İlanın varsayılan ömrü, çabuk bozulan (yiyecek) ilanın ömrü ve kabul edilen en kısa ömür.
    listing_ttl_days: int = 30
    perishable_ttl_hours: int = 48
    min_lifetime_minutes: int = 30
    # Bir kişinin aynı anda açık tutabileceği ilan sayısı (spam önlemi) ve ilan başına etiket üst sınırı.
    max_open_listings: int = 15
    max_tags_per_listing: int = 12
    # Herkese açık koordinatlar yuvarlanır: 2 ondalık yaklaşık 1 km demektir, ilan ev adresini ele vermez.
    public_coord_decimals: int = 2
    # Fotoğraf boyutu üst sınırı: 3 MB.
    max_upload_bytes: int = 3 * 1024 * 1024

    # Talepler ve teslim
    # Bir ilanda aynı anda bekleyebilecek talep sayısı.
    max_pending_per_listing: int = 20
    # Teslim kodu (PIN/QR) için yanlış deneme sınırı: 6 haneli PIN kaba kuvvetle bulunamasın.
    handover_max_failures: int = 5
    handover_window_seconds: int = 300
    # Buluşma için önerilecek güvenli nokta sayısı.
    safe_point_suggestions: int = 4
    # Buluşma saatinden sonra "gelmedi" işaretlemek için beklenecek süre.
    no_show_grace_minutes: int = 30

    # Bir kişiyi bu kadar farklı kişi şikayet ederse yönetici kuyruğunun en üstünde işaretlenir.
    report_flag_threshold: int = 3

    # İstemci hata raporu (POST /client-errors): bir adresten pencere içinde en çok bu kadar rapor, gövde üst sınırı bayt.
    client_error_max_per_window: int = 20
    client_error_window_seconds: int = 60
    client_error_max_bytes: int = 16 * 1024

    # Süresi dolan ilanları kapatan bakım turunun aralığı.
    maintenance_interval_seconds: int = 60

    # Varsayılan harita merkezi (Sivas) ve arama yarıçapı.
    default_lat: float = 39.7505
    default_lon: float = 37.0150
    default_radius_km: float = 25.0

    @property
    def logs_dir(self) -> Path:
        """Günlük dosyalarının klasörü: LOG_DIR verilmişse o, yoksa veritabanının yanındaki logs klasörü."""
        return self.log_dir or self.database_path.parent / "logs"

    @property
    def is_local(self) -> bool:
        """Geliştirme ortamı mı? Açık /docs ve ekranda dönen doğrulama kodu yalnız burada geçerlidir."""
        return self.app_env == "local"


def _load_dotenv(path: Path) -> dict[str, str]:
    """.env dosyasını KEY=değer satırları olarak okur. Boş satırlar ve # ile başlayanlar atlanır."""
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
    """Virgülle ayrılmış metni temiz bir demete çevirir: "a, b,," -> ("a", "b")."""
    return tuple(part.strip() for part in value.split(",") if part.strip())


def load_settings() -> Settings:
    """Ayarları okur ve doğrular. Ortam değişkeni .env dosyasındaki değerin önüne geçer."""
    env = {**_load_dotenv(ROOT / ".env"), **os.environ}
    base = Settings()
    settings = replace(
        base,
        app_env=env.get("APP_ENV", base.app_env),
        database_path=Path(env.get("DATABASE_PATH") or base.database_path),
        upload_dir=Path(env.get("UPLOAD_DIR") or base.upload_dir),
        web_dir=Path(env.get("WEB_DIR") or base.web_dir),
        log_dir=Path(env["LOG_DIR"]) if env.get("LOG_DIR") else None,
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
    """Güvensiz veya kullanılamaz yapılandırmayla açılmayı reddeder (kısa gizli anahtar, eksik SMTP gibi)."""
    for name in ("secret_key", "identity_pepper"):
        if len(getattr(settings, name)) < MIN_SECRET_LENGTH:
            raise SettingsError(f"{name.upper()} must be at least {MIN_SECRET_LENGTH} characters (see .env.example).")
    # Aşağıdaki kurallar yalnız canlı ortam içindir: local ortam mailleri log'a yazarak çalışabilir.
    if settings.is_local:
        return
    if not settings.smtp_host or not settings.smtp_from:
        raise SettingsError("SMTP_HOST and SMTP_FROM are required when APP_ENV is not 'local'.")
    if "phone" in settings.required_verifications:
        raise SettingsError("No SMS provider is connected; set REQUIRED_VERIFICATIONS=email outside 'local'.")
