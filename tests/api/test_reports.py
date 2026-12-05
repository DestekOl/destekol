"""Raporlama testleri: istek günlüğü, istemci hata raporu uç noktası ve tools/diagnose.py.
"""
from __future__ import annotations

import json

from tests.api.test_avatar import PNG
from tests.conftest import PASSWORD

REPORT = {"kind": "image_load", "message": "Failed to load image", "url": "https://destekol.com.tr/uploads/listings/a.jpg",
          "stack": "at foo\nat bar", "app_version": "1.0.0", "platform": "android", "display_mode": "standalone",
          "user_agent": "Mozilla/5.0 (Linux; Android 14) Chrome/130"}


def read(settings, name: str) -> str:
    """Günlük dosyasının metnini döndürür (dosya yoksa boş)."""
    for handler in __import__("logging").getLogger("destekol").handlers + __import__("logging").getLogger("destekol.client").handlers:
        handler.flush()
    path = settings.logs_dir / name
    return path.read_text(encoding="utf-8") if path.exists() else ""


def post_report(world, body=None, **kwargs):
    """İstemci hata raporunu yollar."""
    return world.client.post("/api/v1/client-errors", json=REPORT if body is None else body, **kwargs)


def test_request_line_has_method_path_status_duration_size_and_agent(world):
    """Her istek bir satır bırakır: yöntem, yol, durum, süre, boyut, kullanıcı aracısı."""
    world.client.get("/api/v1/health", headers={"User-Agent": "TestAgent/1.0"})
    line = [row for row in read(world.settings, "server.log").splitlines() if "path=/api/v1/health" in row][-1]
    for part in ("method=GET", "status=200", "ms=", "bytes=", "TestAgent/1.0"):
        assert part in line


def test_query_string_and_secrets_are_never_logged(world):
    """Sorgu dizesi (kod, anahtar), Authorization ve parola günlüğe girmez."""
    person = world.person()
    world.client.post("/api/v1/auth/login", json={"email": person.email, "password": "SECRETPASS999"},
                      headers={"Cookie": "sid=COOKIEVALUE"})
    person.call("GET", "/listings?q=QUERYSECRET&code=123456")
    text = read(world.settings, "server.log")
    for secret in ("SECRETPASS999", "COOKIEVALUE", "QUERYSECRET", "123456", person.token, PASSWORD):
        assert secret not in text
    assert "path=/api/v1/listings " in text


def test_upload_logs_length_and_type_and_failure_is_warning(world):
    """Fotoğraf yükleme satırı Content-Length ve içerik türünü taşır, reddedilen yükleme WARNING olur, dosya içeriği yazılmaz."""
    person = world.person()
    response = person.call("POST", "/auth/me/avatar", files={"avatar": ("x.png", b"not an image at all")})
    assert response.status_code >= 400
    text = read(world.settings, "server.log")
    line = [row for row in text.splitlines() if "path=/api/v1/auth/me/avatar" in row][-1]
    assert "WARNING" in line and "clen=" in line and "multipart/form-data" in line
    assert "not an image at all" not in text
    assert "path=/api/v1/auth/me/avatar" in read(world.settings, "error.log")


def test_missing_upload_is_warning(world):
    """/uploads altında bulunamayan dosya (kayıp fotoğraf) WARNING olarak yazılır."""
    assert world.client.get("/uploads/listings/yok.jpg").status_code == 404
    line = [row for row in read(world.settings, "server.log").splitlines() if "/uploads/listings/yok.jpg" in row][-1]
    assert "WARNING" in line and "status=404" in line


def test_unhandled_exception_is_logged_as_error(world):
    """Yakalanmayan hata ERROR olarak izle birlikte yazılır."""
    def boom():
        raise RuntimeError("kaboom")

    from fastapi.routing import APIRoute
    from fastapi.testclient import TestClient
    # Başa eklenir: derlenmiş web klasörü varsa "/" bağlantısı sondaki yolları yutar.
    world.app.router.routes.insert(0, APIRoute("/boom", boom))
    TestClient(world.app, raise_server_exceptions=False).get("/boom")
    text = read(world.settings, "error.log")
    assert "ERROR" in text and "kaboom" in text and "path=/boom" in text


def test_client_error_is_accepted_and_written_as_json_line(world):
    """Rapor 204 ile kabul edilir ve client-errors.log'a tek JSON satırı olarak düşer."""
    assert post_report(world).status_code == 204
    rows = [json.loads(row) for row in read(world.settings, "client-errors.log").splitlines()]
    assert rows[-1]["kind"] == "image_load" and rows[-1]["url"] == REPORT["url"] and rows[-1]["display_mode"] == "standalone"
    assert rows[-1]["user_id"] is None and "ip" in rows[-1] and "at" in rows[-1]


def test_client_error_attaches_user_id_from_valid_token_only(world):
    """Geçerli anahtar varsa kullanıcı no eklenir, geçersiz anahtar raporu reddettirmez."""
    person = world.person()
    assert post_report(world, headers={"Authorization": f"Bearer {person.token}"}).status_code == 204
    assert post_report(world, headers={"Authorization": "Bearer garbage"}).status_code == 204
    rows = [json.loads(row) for row in read(world.settings, "client-errors.log").splitlines()]
    assert rows[-2]["user_id"] == person.id and rows[-1]["user_id"] is None
    assert person.token not in read(world.settings, "client-errors.log")


def test_client_error_rejects_unknown_kind_and_oversized_fields_and_body(world):
    """Bilinmeyen tür ve çok uzun alan 422, çok büyük gövde 413 alır; hiçbiri yazılmaz."""
    assert post_report(world, {**REPORT, "kind": "other"}).status_code == 422
    assert post_report(world, {**REPORT, "message": "x" * 5000}).status_code == 422
    assert post_report(world, {**REPORT, "stack": "x" * 100_000}).status_code == 413
    assert read(world.settings, "client-errors.log") == ""


def test_client_error_is_rate_limited_per_ip(world):
    """Aynı adresten pencere içinde sınırı aşan raporlar 429 alır."""
    limit = world.settings.client_error_max_per_window
    codes = [post_report(world).status_code for _ in range(limit + 3)]
    assert codes[:limit] == [204] * limit and codes[limit:] == [429] * 3
    assert len(read(world.settings, "client-errors.log").splitlines()) == limit


def test_client_error_text_cannot_forge_log_lines(world):
    """Rapor metnindeki satır sonları kaçışlanır: JSON satırı tek satır kalır."""
    post_report(world, {**REPORT, "message": "a\nINJECTED\r\nline"})
    lines = read(world.settings, "client-errors.log").splitlines()
    assert len(lines) == 1 and json.loads(lines[0])["message"] == "a\nINJECTED\r\nline"


def test_diagnose_report_counts_photos_and_lists_missing_files(world):
    """tools.diagnose: fotoğraflı ilan sayısı, diskte olanlar, eksik dosya listesi ve göç durumu."""
    from tools import diagnose
    person = world.person()
    ok = world.listing(person, title="Var")
    gone = world.listing(person, title="Yok")
    person.call("POST", f"/listings/{ok['id']}/photo", 200, files={"photo": ("a.png", PNG)})
    person.call("POST", f"/listings/{gone['id']}/photo", 200, files={"photo": ("b.png", PNG)})
    missing_row = world.db.execute("SELECT photo_path FROM listings WHERE id = ?", (gone["id"],)).fetchone()[0]
    (world.settings.upload_dir / missing_row).unlink()
    report = diagnose.collect(world.settings)
    assert report["photos"]["listings_with_photo"] == 2 and report["photos"]["files_present"] == 1
    assert report["photos"]["missing"] == [{"listing_id": gone["id"], "photo_path": missing_row}]
    assert report["migrations"]["pending"] == [] and report["migrations"]["applied"]
    assert report["app"]["version"] == world.settings.app_version and report["disk"]["free_bytes"] > 0
    text = diagnose.render(report)
    assert missing_row in text and "Missing" in text
    json.dumps(report)


def test_diagnose_tails_logs_and_survives_missing_database(settings):
    """Günlük yoksa ve veritabanı yoksa bile rapor hata vermez; günlüğün son satırları gelir."""
    from tools import diagnose
    settings.logs_dir.mkdir(parents=True)
    (settings.logs_dir / "error.log").write_text("\n".join(f"line {i}" for i in range(50)), encoding="utf-8")
    report = diagnose.collect(settings, tail=5)
    assert report["logs"]["error.log"][-1] == "line 49" and len(report["logs"]["error.log"]) == 5
    assert report["logs"]["client-errors.log"] == []
    assert report["photos"]["listings_with_photo"] == 0 and report["migrations"]["applied"] == []
