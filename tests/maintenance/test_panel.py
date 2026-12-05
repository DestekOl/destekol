"""Bakım paneli (Q25) testleri: yalnız yerel erişim, giriş, CSRF, rol verme/alma, güncelleme, yedek, durum.

Panel gerçek kurallarla sınanır: istemci adresi ve Host loopback olarak verilir, kapıya test özel gevşetme konmamıştır.
"""
from __future__ import annotations

import re
import sqlite3
import threading
import time

import pytest
from fastapi.testclient import TestClient

from api.main import create_app as create_public_app
from maintenance.app import create_app
from maintenance.auth import PasswordStore
from maintenance.config import PanelConfig, PanelConfigError, check_bind_host, load_panel_config
from tools import updater

PANEL_PASSWORD = "yerel-parola-123"
LOCAL = {"base_url": "http://127.0.0.1:8091", "client": ("127.0.0.1", 50000)}


def csrf_of(response) -> str:
    """Sayfadaki ilk csrf gizli alanının değeri."""
    return re.search(r'name="csrf" value="([^"]+)"', response.text).group(1)


@pytest.fixture
def env(world, tmp_path):
    """Gerçek (geçici) veritabanı, güncelleyici ayarı ve parolası kurulmuş panel."""
    live = tmp_path / "live"
    cfg = updater.load_config(values={
        "REPO_DIR": str(tmp_path), "DATABASE_PATH": str(world.settings.database_path),
        "UPLOAD_DIR": str(tmp_path / "uploads"), "BACKUP_DIR": str(live / "backups"), "STATE_DIR": str(live / "updates"),
        "SERVICE_RESTART_CMD": '{python} -c "pass"'})
    PasswordStore.beside(cfg.state_dir, 10).set(PANEL_PASSWORD)
    now = [0.0]
    app = create_app(world.settings, PanelConfig(login_max_failures=3, idle_minutes=10), cfg, clock=lambda: now[0])
    world.panel_cfg, world.panel_app, world.now = cfg, app, now
    world.panel = TestClient(app, follow_redirects=False, **LOCAL)
    return world


def sign_in(client: TestClient) -> str:
    """Parolayla girer, oturumun CSRF belirtecini döner."""
    form = client.get("/login")
    response = client.post("/login", data={"csrf": csrf_of(form), "password": PANEL_PASSWORD})
    assert response.status_code == 303, response.text
    return csrf_of(client.get("/users"))


def test_remote_client_is_refused(env):
    remote = TestClient(env.panel_app, base_url="http://127.0.0.1:8091", client=("203.0.113.9", 4000))
    assert remote.get("/login").status_code == 403
    assert TestClient(env.panel_app, base_url="http://127.0.0.1", client=("::ffff:10.0.0.5", 1)).get("/login").status_code == 403


@pytest.mark.parametrize("header", ["X-Forwarded-For", "Forwarded", "CF-Connecting-IP", "CF-Ray", "X-Forwarded-Host"])
def test_forwarding_headers_are_refused_even_from_loopback(env, header):
    assert env.panel.get("/login").status_code == 200
    assert env.panel.get("/login", headers={header: "198.51.100.7"}).status_code == 403


def test_foreign_host_header_is_refused(env):
    other = TestClient(env.panel_app, base_url="http://destekol.com.tr", client=("127.0.0.1", 1))
    assert other.get("/login").status_code == 403


def test_unauthenticated_requests_are_redirected_to_login(env):
    for path in ("/", "/users", "/update", "/backups", "/status"):
        response = env.panel.get(path)
        assert response.status_code == 303 and response.headers["location"] in ("/login", "/users"), path
    assert env.panel.get("/users").headers["location"] == "/login"


def test_panel_without_password_shows_only_instructions(env):
    env.panel_cfg.state_dir.joinpath("maintenance.pass").unlink()
    page = env.panel.get("/login")
    assert page.status_code == 200 and "set-password" in page.text and "<input" not in page.text
    assert env.panel.get("/users").headers["location"] == "/login"


def test_wrong_password_is_rate_limited(env):
    csrf = csrf_of(env.panel.get("/login"))
    for _ in range(3):
        assert env.panel.post("/login", data={"csrf": csrf, "password": "yanlis"}).status_code == 401
    locked = env.panel.post("/login", data={"csrf": csrf, "password": PANEL_PASSWORD})
    assert locked.status_code == 429
    assert env.panel.get("/users").status_code == 303


def test_session_cookie_flags_and_idle_timeout(env):
    form = env.panel.get("/login")
    cookie = form.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie
    sign_in(env.panel)
    assert env.panel.get("/users").status_code == 200
    env.now[0] += 11 * 60
    assert env.panel.get("/users").status_code == 303


def test_post_without_csrf_is_forbidden(env):
    csrf = sign_in(env.panel)
    user = env.person("Ali")
    assert env.panel.post(f"/users/{user.id}/role", data={"action": "grant", "confirm": "yes"}).status_code == 403
    assert env.panel.post(f"/users/{user.id}/role", data={"csrf": "x", "action": "grant", "confirm": "yes"}).status_code == 403
    assert env.panel.post("/login", data={"password": PANEL_PASSWORD}).status_code == 403
    assert env.panel.post("/update/apply", data={"confirm": "yes"}).status_code == 403
    assert env.panel.post("/backups/create").status_code == 403
    assert env.db.execute("SELECT role FROM users WHERE id = ?", (user.id,)).fetchone()[0] == "USER"
    assert csrf


def test_grant_and_revoke_admin_is_audited(env):
    env.admin  # en az bir yönetici olsun
    user = env.person("Ali")
    csrf = sign_in(env.panel)
    found = env.panel.get("/users", params={"q": user.email})
    assert user.email in found.text and "Yönetici yap" in found.text
    confirm = env.panel.get(f"/users/{user.id}/confirm", params={"action": "grant"})
    assert confirm.status_code == 200 and user.email in confirm.text
    done = env.panel.post(f"/users/{user.id}/role", data={"csrf": csrf, "action": "grant", "confirm": "yes"})
    assert done.status_code == 303
    assert env.db.execute("SELECT role FROM users WHERE id = ?", (user.id,)).fetchone()[0] == "ADMIN"
    assert "Yönetici yetkisi verildi" in env.panel.get("/users").text
    env.panel.post(f"/users/{user.id}/role", data={"csrf": csrf, "action": "revoke", "confirm": "yes"})
    assert env.db.execute("SELECT role FROM users WHERE id = ?", (user.id,)).fetchone()[0] == "USER"
    rows = env.db.execute("SELECT actor_id, action, detail, ip_address FROM audit_logs WHERE action LIKE 'user.role_%' "
                          "ORDER BY id").fetchall()
    assert [r["action"] for r in rows] == ["user.role_granted", "user.role_revoked"]
    assert rows[0]["actor_id"] is None and rows[0]["ip_address"] == "127.0.0.1"
    assert '"maintenance-panel"' in rows[0]["detail"] and f'"target_id": {user.id}' in rows[0]["detail"]


def test_role_change_needs_confirmation_field(env):
    user = env.person("Ali")
    csrf = sign_in(env.panel)
    assert env.panel.post(f"/users/{user.id}/role", data={"csrf": csrf, "action": "grant"}).status_code == 400
    assert env.db.execute("SELECT role FROM users WHERE id = ?", (user.id,)).fetchone()[0] == "USER"


def test_last_admin_cannot_be_revoked(env):
    admin = env.admin
    csrf = sign_in(env.panel)
    env.panel.post(f"/users/{admin.id}/role", data={"csrf": csrf, "action": "revoke", "confirm": "yes"})
    assert env.db.execute("SELECT role FROM users WHERE id = ?", (admin.id,)).fetchone()[0] == "ADMIN"
    assert "Son yönetici" in env.panel.get("/users").text
    assert env.db.execute("SELECT count(*) FROM audit_logs WHERE action = 'user.role_revoked'").fetchone()[0] == 0


def test_update_page_uses_updater(env, monkeypatch):
    calls, applied = [], threading.Event()
    monkeypatch.setattr(updater, "check", lambda cfg: calls.append("check") or {
        "branch": "main", "current": "a" * 40, "remote": "b" * 40, "ahead": 1, "commits": ["bbb1111 yeni ozellik"],
        "update_available": True, "message": "Yeni sürüm var: 1 commit."})
    monkeypatch.setattr(updater, "apply", lambda cfg, trigger="manual": calls.append(("apply", trigger)) or applied.set()
                        or {"status": "updated", "trigger": trigger, "from": "a" * 40, "to": "b" * 40, "error": None,
                            "started": "t"})
    monkeypatch.setattr(updater, "status", lambda cfg: {"commit": "aaa1111 son", "branch": "main",
                                                        "schedule": "*-*-* 04:00:00", "service": "destekol-api",
                                                        "running": False, "last_run": None})
    monkeypatch.setattr(updater, "history", lambda cfg, limit=20: [
        {"started": "2026-12-01T04:00:00+00:00", "trigger": "timer", "status": "up-to-date", "from": "a" * 40, "to": "a" * 40}])
    csrf = sign_in(env.panel)
    page = env.panel.get("/update")
    assert "aaa1111 son" in page.text and "*-*-* 04:00:00" in page.text and "timer" in page.text
    env.panel.post("/update/check", data={"csrf": csrf})
    assert "bbb1111 yeni ozellik" in env.panel.get("/update").text and "check" in calls
    assert env.panel.post("/update/apply", data={"csrf": csrf}).status_code == 400  # onay alanı yok
    env.panel.post("/update/apply", data={"csrf": csrf, "confirm": "yes"})
    assert applied.wait(5) and ("apply", "panel") in calls


def test_update_is_not_started_twice(env, monkeypatch):
    release, started, count = threading.Event(), threading.Event(), []

    def slow_apply(cfg, trigger="manual"):
        count.append(1)
        started.set()
        release.wait(5)
        return {"status": "updated", "trigger": trigger, "from": None, "to": None, "error": None, "started": "t"}

    monkeypatch.setattr(updater, "apply", slow_apply)
    csrf = sign_in(env.panel)
    data = {"csrf": csrf, "confirm": "yes"}
    env.panel.post("/update/apply", data=data)
    assert started.wait(5)
    env.panel.post("/update/apply", data=data)
    page = env.panel.get("/update")
    assert 'http-equiv="refresh"' in page.text and "sürüyor" in page.text
    release.set()
    assert len(count) == 1


def test_status_page_renders_diagnose_and_logs(env):
    logs = env.settings.logs_dir
    logs.mkdir(parents=True, exist_ok=True)
    (logs / "error.log").write_text("boom <b>x</b>\n", encoding="utf-8")
    sign_in(env.panel)
    page = env.panel.get("/status")
    assert page.status_code == 200
    assert "Migrations:" in page.text and "Listing photos:" in page.text
    assert "boom &lt;b&gt;x&lt;/b&gt;" in page.text and "server.log" in page.text and "client-errors.log" in page.text


def test_backup_and_restore_need_typed_name_and_take_safety_backup(env, monkeypatch):
    monkeypatch.setattr(updater, "_health", lambda cfg: None)
    csrf = sign_in(env.panel)
    env.db.execute("CREATE TABLE marker_before (v INTEGER)")
    env.panel.post("/backups/create", data={"csrf": csrf})
    first = env.panel_cfg.backup_dir
    names = sorted(p.name for p in first.iterdir())
    assert len(names) == 1 and names[0] in env.panel.get("/backups").text
    env.db.execute("CREATE TABLE marker_after (v INTEGER)")
    # Yanlış ad: hiçbir şey olmaz.
    env.panel.post(f"/backups/{names[0]}/restore", data={"csrf": csrf, "typed": "yanlis"})
    assert len(list(first.iterdir())) == 1
    assert env.db.execute("SELECT name FROM sqlite_master WHERE name = 'marker_after'").fetchone()
    # Doğru ad: önce güvenlik yedeği, sonra geri yükleme.
    assert env.panel.get(f"/backups/{names[0]}/restore").status_code == 200
    time.sleep(1.1)  # yedek adları saniye çözünürlüklüdür: güvenlik yedeği ilkinin üstüne yazılmasın
    done = env.panel.post(f"/backups/{names[0]}/restore", data={"csrf": csrf, "typed": names[0]})
    assert done.status_code == 303
    after = sorted(p.name for p in first.iterdir())
    assert len(after) == 2 and names[0] in after
    check = sqlite3.connect(env.settings.database_path)
    tables = {r[0] for r in check.execute("SELECT name FROM sqlite_master")}
    check.close()
    assert "marker_before" in tables and "marker_after" not in tables
    assert "Geri yüklendi" in env.panel.get("/backups").text


def test_restore_rejects_unknown_backup_names(env):
    sign_in(env.panel)
    assert env.panel.get("/backups/..%2f..%2fetc/restore").status_code == 404
    assert env.panel.get("/backups/2020-01-01_000000/restore").status_code == 404


def test_public_api_has_no_maintenance_routes(settings):
    app = create_public_app(settings)
    paths = {getattr(route, "path", "") for route in app.routes}
    assert not any("maintenance" in p or p.startswith("/backups") or p.startswith("/update") or p == "/login" for p in paths)
    client = TestClient(app)
    assert client.get("/login").status_code in (404, 405) or client.get("/login").headers["content-type"].startswith("text/html")
    assert "mp_session" not in client.get("/login").headers.get("set-cookie", "")


def test_panel_refuses_non_loopback_bind(tmp_path):
    for host in ("127.0.0.1", "::1", "localhost", "127.0.0.5"):
        check_bind_host(host)
    for host in ("0.0.0.0", "192.168.1.10", "::", "destekol.com.tr"):
        with pytest.raises(PanelConfigError):
            check_bind_host(host)
    env_file = tmp_path / "update.env"
    env_file.write_text("MAINTENANCE_HOST=0.0.0.0\n", encoding="utf-8")
    with pytest.raises(PanelConfigError):
        load_panel_config(env_file)
    env_file.write_text("MAINTENANCE_PORT=9123\n", encoding="utf-8")
    assert load_panel_config(env_file).port == 9123 and load_panel_config(tmp_path / "none.env").port == 8091


def test_password_file_holds_only_a_hash(tmp_path):
    store = PasswordStore(tmp_path / "x" / "maintenance.pass", 10)
    with pytest.raises(PanelConfigError):
        store.set("kisa")
    store.set(PANEL_PASSWORD)
    text = store.path.read_text(encoding="utf-8")
    assert PANEL_PASSWORD not in text and text.startswith("scrypt$") and store.verify(PANEL_PASSWORD)
    assert not store.verify("baska")
