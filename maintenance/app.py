"""Bakım paneli uygulaması: genel API'den ayrı bir FastAPI örneği (127.0.0.1, kendi portu, kendi girişi)."""
from __future__ import annotations

import hmac
import time
from pathlib import Path
from typing import Callable
from urllib.parse import quote_plus

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from starlette.exceptions import HTTPException as StarletteHTTPException

from api.config.settings import Settings, load_settings
from api.core import database as db
from api.core.ratelimit import FailureLimiter
from maintenance import ops, users as users_service, views
from maintenance.auth import PasswordStore, Session, SessionStore
from maintenance.config import PanelConfig, load_panel_config
from maintenance.guard import LocalOnlyMiddleware
from maintenance.texts import T
from tools import diagnose, updater

COOKIE = "mp_session"
SECURITY_HEADERS = {
    "Cache-Control": "no-store", "X-Frame-Options": "DENY", "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'",
}
STATUS_LOGS = ("server.log", "error.log", "client-errors.log")
STATUS_LOG_LINES = 40
HISTORY_LIMIT = 15


def create_app(settings: Settings | None = None, panel: PanelConfig | None = None, update_cfg: updater.Config | None = None,
               *, clock: Callable[[], float] = time.monotonic) -> FastAPI:
    """Paneli kurar. clock yalnız testlerde (oturum zaman aşımı) değiştirilir."""
    panel = panel or load_panel_config()
    update_cfg = update_cfg or updater.load_config()
    settings = settings or load_settings()
    store = PasswordStore.beside(update_cfg.state_dir, panel.min_password_length)
    sessions = SessionStore(panel.idle_minutes * 60, clock)
    limiter = FailureLimiter(panel.login_max_failures, panel.login_window_seconds, clock)
    job = ops.UpdateJob()
    app = FastAPI(title="Destekol maintenance", docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(LocalOnlyMiddleware)

    @app.middleware("http")
    async def headers(request: Request, call_next):
        """Her cevaba önbellekleme ve çerçeveleme karşıtı güvenlik başlıkları."""
        response = await call_next(request)
        for key, value in SECURITY_HEADERS.items():
            response.headers[key] = value
        return response

    def html(text: str, status: int = 200) -> HTMLResponse:
        return HTMLResponse(text, status_code=status)

    def redirect(path: str) -> RedirectResponse:
        return RedirectResponse(path, status_code=303)

    def need(request: Request) -> Session:
        """Giriş yapmış oturumu döner; yoksa /login'e yönlendirir (parola ayarsızsa orada yönerge görünür)."""
        session = sessions.get(request.cookies.get(COOKIE))
        if not store.exists() or session is None or not session.authed:
            raise HTTPException(303, headers={"Location": "/login"})
        return session

    def csrf_ok(session: Session | None, token: str) -> None:
        """POST'larda belirteç yoksa veya yanlışsa 403."""
        if session is None or not token or not hmac.compare_digest(token, session.csrf):
            raise HTTPException(403, T["csrf_failed"])

    def flash_of(session: Session) -> list[str]:
        """Bir önceki işlemin iletilerini bir kez gösterip temizler."""
        items, session.flash = session.flash, []
        return items

    def open_db():
        """API ile aynı veritabanı yolu (load_settings). Dosya yoksa boş veritabanı yaratılmasın diye önce bakılır."""
        if not settings.database_path.is_file():
            raise HTTPException(503, T["no_database"].format(path=settings.database_path))
        return db.connect(settings.database_path)

    # --- giriş / çıkış ---------------------------------------------------------------------------------------
    @app.get("/")
    def index() -> RedirectResponse:
        return redirect("/users")

    @app.get("/login")
    def login_form(request: Request) -> Response:
        if not store.exists():
            return html(views.setup_page())
        session = sessions.get(request.cookies.get(COOKIE))
        if session is None:
            session = sessions.create()
        response = html(views.login_page(session.csrf))
        response.set_cookie(COOKIE, session.id, httponly=True, samesite="strict", path="/")
        return response

    @app.post("/login")
    def login(request: Request, csrf: str = Form(""), password: str = Form("")) -> Response:
        if not store.exists():
            return html(views.setup_page())
        old = sessions.get(request.cookies.get(COOKIE))
        csrf_ok(old, csrf)
        wait = limiter.retry_after("login")
        if wait:
            return html(views.login_page(old.csrf, T["login_locked"].format(seconds=wait)), 429)
        if not store.verify(password):
            limiter.record_failure("login")
            return html(views.login_page(old.csrf, T["login_wrong"]), 401)
        limiter.reset("login")
        sessions.destroy(old.id)
        fresh = sessions.create(authed=True)
        response = redirect("/users")
        response.set_cookie(COOKIE, fresh.id, httponly=True, samesite="strict", path="/")
        return response

    @app.post("/logout")
    def logout(request: Request, csrf: str = Form("")) -> Response:
        session = need(request)
        csrf_ok(session, csrf)
        sessions.destroy(session.id)
        response = redirect("/login")
        response.delete_cookie(COOKIE, path="/")
        return response

    # --- kullanıcılar ve roller ------------------------------------------------------------------------------
    @app.get("/users")
    def users_list(request: Request, q: str = "") -> Response:
        session = need(request)
        conn = open_db()
        try:
            rows = users_service.search(conn, q[:100])
        finally:
            conn.close()
        return html(views.users_page(session.csrf, q[:100], rows, flash_of(session)))

    @app.get("/users/{user_id}/confirm")
    def users_confirm(request: Request, user_id: int, action: str = "", q: str = "") -> Response:
        session = need(request)
        if action not in ("grant", "revoke"):
            raise HTTPException(404, T["not_found"])
        conn = open_db()
        try:
            user = users_service.get(conn, user_id)
        finally:
            conn.close()
        if user is None:
            raise HTTPException(404, T["user_missing"])
        return html(views.role_confirm_page(session.csrf, user, action, q[:100]))

    @app.post("/users/{user_id}/role")
    def users_role(request: Request, user_id: int, csrf: str = Form(""), action: str = Form(""),
                   confirm: str = Form(""), q: str = Form("")) -> Response:
        session = need(request)
        csrf_ok(session, csrf)
        if action not in ("grant", "revoke") or confirm != "yes":
            raise HTTPException(400, T["not_found"])
        conn = open_db()
        try:
            try:
                key, user = users_service.set_role(conn, user_id, action == "grant")
                session.flash.append(T[key].format(email=user["email"]))
            except users_service.RoleError as exc:
                session.flash.append(T[exc.args[0]])
        finally:
            conn.close()
        return redirect("/users" + (f"?q={quote_plus(q[:100])}" if q else ""))

    # --- güncelleme ------------------------------------------------------------------------------------------
    @app.get("/update")
    def update_view(request: Request) -> Response:
        session = need(request)
        status = ops.safe_status(update_cfg)
        log = ops.log_tail(update_cfg.log_file) if (job.running or status.get("running")) else []
        return html(views.update_page(session.csrf, status, job, updater.history(update_cfg, HISTORY_LIMIT), log,
                                      flash_of(session)))

    @app.post("/update/check")
    def update_check(request: Request, csrf: str = Form("")) -> Response:
        session = need(request)
        csrf_ok(session, csrf)
        job.check(update_cfg)
        return redirect("/update")

    @app.post("/update/apply")
    def update_apply(request: Request, csrf: str = Form(""), confirm: str = Form("")) -> Response:
        session = need(request)
        csrf_ok(session, csrf)
        if confirm != "yes":
            raise HTTPException(400, T["update_apply_confirm"])
        session.flash.append(T["update_started"] if job.start(update_cfg) else T["update_busy"])
        return redirect("/update")

    # --- yedekler --------------------------------------------------------------------------------------------
    @app.get("/backups")
    def backups_view(request: Request) -> Response:
        session = need(request)
        return html(views.backups_page(session.csrf, ops.list_backups(update_cfg), flash_of(session)))

    @app.post("/backups/create")
    def backups_create(request: Request, csrf: str = Form("")) -> Response:
        session = need(request)
        csrf_ok(session, csrf)
        try:
            session.flash.append(T["backup_done"].format(name=ops.take_backup(update_cfg)))
        except updater.StepFailed as exc:
            session.flash.append(T["backup_failed"].format(error=exc))
        return redirect("/backups")

    @app.get("/backups/{name}/restore")
    def restore_form(request: Request, name: str) -> Response:
        session = need(request)
        if name not in {row["name"] for row in ops.list_backups(update_cfg)}:
            raise HTTPException(404, T["not_found"])
        return html(views.restore_page(session.csrf, name))

    @app.post("/backups/{name}/restore")
    def restore_run(request: Request, name: str, csrf: str = Form(""), typed: str = Form("")) -> Response:
        session = need(request)
        csrf_ok(session, csrf)
        if name not in {row["name"] for row in ops.list_backups(update_cfg)}:
            raise HTTPException(404, T["not_found"])
        if typed.strip() != name:
            session.flash.append(T["restore_mismatch"])
            return redirect("/backups")
        try:
            safety, error = ops.restore_backup(update_cfg, name)
        except updater.Busy:
            session.flash.append(T["restore_busy"])
            return redirect("/backups")
        except updater.StepFailed as exc:  # güvenlik yedeği bile alınamadı: hiçbir şeye dokunulmadı
            session.flash.append(T["backup_failed"].format(error=exc))
            return redirect("/backups")
        session.flash.append(T["restore_failed"].format(error=error, safety=safety) if error
                             else T["restore_done"].format(name=name, safety=safety))
        return redirect("/backups")

    # --- durum ve raporlar -----------------------------------------------------------------------------------
    @app.get("/status")
    def status_view(request: Request) -> Response:
        session = need(request)
        text, error = "", ""
        try:
            report = diagnose.collect(settings, tail=0)
            report["logs"] = {}  # günlük sonları aşağıda ayrıca (daha fazla dosya, daha çok satır) gösterilir
            text = diagnose.render(report)
        except Exception as exc:  # bozuk/eksik veritabanı paneli düşürmesin
            error = str(exc)
        logs = {name: ops.log_tail(Path(settings.logs_dir) / name, STATUS_LOG_LINES) for name in STATUS_LOGS}
        return html(views.status_page(session.csrf, text, error, logs))

    @app.exception_handler(StarletteHTTPException)
    async def plain_errors(request: Request, exc: StarletteHTTPException) -> Response:
        """Yönlendirme istisnaları olduğu gibi; hatalar sade bir sayfa olarak."""
        if exc.status_code == 303:
            return Response(status_code=303, headers=exc.headers)
        session = sessions.get(request.cookies.get(COOKIE))
        return html(views.message_page(str(exc.detail), str(exc.detail), "/users", session.csrf if session and session.authed else ""),
                    exc.status_code)

    return app
