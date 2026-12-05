"""Uygulama fabrikası: FastAPI uygulamasını kurar ve bütün parçaları birbirine bağlar.

Katman: giriş noktası (router, servis ve repository katmanlarının üstünde durur).
Çalıştırma: uvicorn api.main:create_app --factory --reload
Sırayla şunları yapar: ayarları okur, veritabanı göçlerini (migration) uygular, mail ve SMS gönderici gibi
ortak servisleri kurar, hata yakalayıcıları ve CORS ayarını ekler, router'ları /api/v1 altına bağlar.
Testler ve tools/dump_schema.py de uygulamayı buradaki create_app ile ayağa kaldırır.
"""
from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool

from api.config.settings import Settings, load_settings
from api.core.context import Ctx, Services
from api.core.database import connect
from api.core.errors import install_error_handlers
from api.core.logs import BodyLimitMiddleware, RequestLogMiddleware, setup_logging
from api.core.outbox import build_mailer, build_sms
from api.core.ratelimit import FailureLimiter
from api.routers import accounts, admin, community, diagnostics, listings, requests, system
from api.services import moderation
from db.migrate import migrate

logger = logging.getLogger("destekol")
# Bütün uç noktalar sürüm önekinin altındadır: ileride uyumsuz bir değişiklik /api/v2 olarak yan yana yaşayabilir.
API_PREFIX = "/api/v1"
ROUTERS = (system.router, accounts.router, listings.router, requests.router, community.router, admin.router, diagnostics.router)


class WebFiles(StaticFiles):
    """Derlenmiş web uygulamasının dosyaları. Dosya adları sürümden sürüme değişmediği için tarayıcı ve Cloudflare
    her seferinde yenisi var mı diye sorar (no-cache), güncelleme kimsede eski kalmaz."""

    async def get_response(self, path, scope):
        """Dosyayı önbellek ve güvenlik başlıklarıyla döndürür."""
        response = await super().get_response(path, scope)
        response.headers.update({
            "Cache-Control": "no-cache",
            "X-Content-Type-Options": "nosniff",
            # Site başka bir sayfanın içine gömülüp kullanıcıya gizlice tıklatılamasın.
            "X-Frame-Options": "DENY",
            "Referrer-Policy": "strict-origin-when-cross-origin",
        })
        return response


class UploadFiles(StaticFiles):
    """Yüklenen fotoğraflar. Başlıklar isteği yapan siteye (Origin) bağlı değildir: Cloudflare önbelleğe aldığı kopyayı
    Origin'e bakmadan herkese verir, Origin'siz istekle önbelleğe girmiş kopyada CORS başlığı olmazsa fetch ile resim
    çeken web istemcisi (Flutter CanvasKit) onu okuyamaz. Fotoğraflar zaten herkese açıktır, çerez veya oturum taşımaz."""

    async def get_response(self, path, scope):
        """Dosyayı her kaynaktan okunabilir (CORS ve CORP) başlıklarla döndürür."""
        response = await super().get_response(path, scope)
        response.headers.update({"Access-Control-Allow-Origin": "*", "Cross-Origin-Resource-Policy": "cross-origin"})
        return response


def build_services(settings: Settings) -> Services:
    """Süreç boyunca tek kez kurulan ortak servisleri (mail, SMS, hız sınırlayıcılar) hazırlar."""
    return Services(
        settings=settings,
        mailer=build_mailer(settings),
        sms=build_sms(settings),
        login_limiter=FailureLimiter(settings.login_max_failures, settings.login_window_seconds),
        handover_limiter=FailureLimiter(settings.handover_max_failures, settings.handover_window_seconds),
        client_error_limiter=FailureLimiter(settings.client_error_max_per_window, settings.client_error_window_seconds),
    )


def run_maintenance(services: Services) -> None:
    """Bir bakım turu: süresi dolan ilanları ve bekleyen talepleri kendi bağlantısıyla kapatır."""
    conn = connect(services.settings.database_path)
    try:
        moderation.expire_due(Ctx(conn=conn, services=services))
    finally:
        conn.close()


async def _maintenance_loop(services: Services) -> None:
    """Uygulama açık kaldığı sürece belirli aralıkla bakım turunu çalıştıran arka plan döngüsü."""
    while True:
        await asyncio.sleep(services.settings.maintenance_interval_seconds)
        try:
            await run_in_threadpool(run_maintenance, services)
        except Exception:  # tek bir turun hatası döngüyü öldürmesin, bir sonraki turda yeniden denenir
            logger.exception("maintenance pass failed")


def create_app(settings: Settings | None = None) -> FastAPI:
    """Uygulamayı kurar. Ayar verilmezse .env ve ortam değişkenlerinden okunur (testler kendi ayarını verir)."""
    settings = settings or load_settings()
    # Her açılışta bekleyen göçler uygulanır: veritabanı hiçbir zaman kodun beklediğinden eski şemada kalmaz.
    migrate(settings.database_path)
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    setup_logging(settings.logs_dir)
    services = build_services(settings)

    # Uygulama açılırken bakım döngüsünü başlatır, kapanırken iptal eder.
    @asynccontextmanager
    async def lifespan(_: FastAPI):
        """Uygulama ömrü: açılışta bakım döngüsü başlar, kapanışta iptal edilir."""
        task = asyncio.create_task(_maintenance_loop(services))
        yield
        task.cancel()

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        # Canlı ortamda API belgesi kapalıdır: uç nokta listesini herkese göstermemek için.
        docs_url="/docs" if settings.is_local else None,
        openapi_url="/openapi.json" if settings.is_local else None,
        redoc_url=None,
        lifespan=lifespan,
    )
    # Servisleri uygulamaya iliştirir: bağımlılıklar (routers/deps.py) istek başına buradan alır.
    app.state.services = services
    install_error_handlers(app)
    # CORS: tarayıcıdaki web uygulaması başka bir adresten (ör. localhost:5500) bu API'yi çağırabilsin.
    if settings.cors_origins:
        app.add_middleware(CORSMiddleware, allow_origins=list(settings.cors_origins), allow_methods=["*"],
                           allow_headers=["*"])
    # Rapor uç noktasının gövdesi sınırlıdır (girişsiz açık); günlük ara katmanı en dışta durur, reddedilenleri de yazar.
    app.add_middleware(BodyLimitMiddleware, path=f"{API_PREFIX}/client-errors", max_bytes=settings.client_error_max_bytes)
    app.add_middleware(RequestLogMiddleware)
    for router in ROUTERS:
        app.include_router(router, prefix=API_PREFIX)
    # Yüklenen fotoğraflar doğrudan dosya olarak sunulur.
    app.mount("/uploads", UploadFiles(directory=settings.upload_dir), name="uploads")
    # En sona bağlanır: "/" altındaki diğer bütün yollar (API, fotoğraflar) önce denenir.
    if (settings.web_dir / "index.html").exists():
        app.mount("/", WebFiles(directory=settings.web_dir, html=True), name="web")
    return app
