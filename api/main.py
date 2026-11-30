"""Application factory. Run with: uvicorn api.main:create_app --factory --reload"""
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
from api.core.outbox import build_mailer, build_sms
from api.core.ratelimit import FailureLimiter
from api.routers import accounts, admin, community, listings, requests, system
from api.services import moderation
from db.migrate import migrate

logger = logging.getLogger("destekol")
API_PREFIX = "/api/v1"
ROUTERS = (system.router, accounts.router, listings.router, requests.router, community.router, admin.router)


def build_services(settings: Settings) -> Services:
    return Services(
        settings=settings,
        mailer=build_mailer(settings),
        sms=build_sms(settings),
        login_limiter=FailureLimiter(settings.login_max_failures, settings.login_window_seconds),
        handover_limiter=FailureLimiter(settings.handover_max_failures, settings.handover_window_seconds),
    )


def run_maintenance(services: Services) -> None:
    conn = connect(services.settings.database_path)
    try:
        moderation.expire_due(Ctx(conn=conn, services=services))
    finally:
        conn.close()


async def _maintenance_loop(services: Services) -> None:
    while True:
        await asyncio.sleep(services.settings.maintenance_interval_seconds)
        try:
            await run_in_threadpool(run_maintenance, services)
        except Exception:  # keep the loop alive; a failed pass is retried on the next tick
            logger.exception("maintenance pass failed")


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or load_settings()
    migrate(settings.database_path)
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    services = build_services(settings)

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        task = asyncio.create_task(_maintenance_loop(services))
        yield
        task.cancel()

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        docs_url="/docs" if settings.is_local else None,
        openapi_url="/openapi.json" if settings.is_local else None,
        redoc_url=None,
        lifespan=lifespan,
    )
    app.state.services = services
    install_error_handlers(app)
    if settings.cors_origins:
        app.add_middleware(CORSMiddleware, allow_origins=list(settings.cors_origins), allow_methods=["*"],
                           allow_headers=["*"])
    for router in ROUTERS:
        app.include_router(router, prefix=API_PREFIX)
    app.mount("/uploads", StaticFiles(directory=settings.upload_dir), name="uploads")
    return app
