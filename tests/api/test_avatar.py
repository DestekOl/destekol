"""Profil resmi testleri: yükleme, değiştirme, kaldırma, doğrulama, görünürlük ve hesap kapatma.
"""
from __future__ import annotations

from tests.conftest import PASSWORD

# Geçerli PNG imzasıyla başlayan küçük sahte dosya (resim doğrulamasını geçmek için yeterli).
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 64
URL = "/auth/me/avatar"


def upload(person, data: bytes = PNG, name: str = "me.png", expect: int = 200):
    """Profil resmini yükler ve cevabı (MeOut) döndürür."""
    return person.call("POST", URL, expect, files={"avatar": (name, data)}).json()


def test_upload_sets_avatar_url_and_stores_the_file(world):
    """Yükleme avatar_url'yi doldurur, dosya upload_dir/avatars altında rastgele adla durur ve /uploads üzerinden açılır."""
    person = world.person()
    assert person.get("/auth/me")["avatar_url"] is None
    url = upload(person, name="../../evil.exe")["avatar_url"]
    assert url.startswith("/uploads/avatars/") and "evil" not in url
    assert (world.settings.upload_dir / url.removeprefix("/uploads/")).read_bytes() == PNG
    assert world.client.get(url).status_code == 200
    assert person.get("/auth/me")["avatar_url"] == url


def test_replace_deletes_the_old_file(world):
    """Yeni resim yüklenince eski dosya diskten silinir."""
    person = world.person()
    first = upload(person)["avatar_url"]
    second = upload(person)["avatar_url"]
    assert first != second
    assert world.client.get(second).status_code == 200
    assert world.client.get(first).status_code == 404


def test_delete_clears_avatar_and_file(world):
    """Kaldırma avatar_url'yi boşaltır ve dosyayı siler. Resmi olmayan biri için de hata vermez."""
    person = world.person()
    url = upload(person)["avatar_url"]
    assert person.call("DELETE", URL, 200).json()["avatar_url"] is None
    assert world.client.get(url).status_code == 404
    assert person.call("DELETE", URL, 200).json()["avatar_url"] is None


def test_too_large_and_non_image_are_rejected(world):
    """Büyük dosya 413, resim olmayan içerik 415 verir ve mevcut resim korunur."""
    person = world.person()
    good = upload(person)["avatar_url"]
    assert upload(person, b"<script>", expect=415)
    assert upload(person, PNG + b"0" * world.settings.max_upload_bytes, expect=413)
    assert person.get("/auth/me")["avatar_url"] == good


def test_avatar_needs_login(world):
    """Girişsiz yükleme ve kaldırma 401 verir."""
    assert world.client.post("/api/v1/auth/me/avatar", files={"avatar": ("a.png", PNG)}).status_code == 401
    assert world.client.delete("/api/v1/auth/me/avatar").status_code == 401


def test_avatar_is_visible_on_public_profile_and_listing_owner(world):
    """Başkaları avatarı herkese açık profilde ve ilanın sahip özetinde görür, resmi olmayanda alan boştur."""
    owner, other = world.person(), world.person()
    listing = world.listing(owner)
    assert other.get(f"/users/{owner.id}/profile")["user"]["avatar_url"] is None
    assert other.get(f"/listings/{listing['id']}")["owner"]["avatar_url"] is None
    url = upload(owner)["avatar_url"]
    assert other.get(f"/users/{owner.id}/profile")["user"]["avatar_url"] == url
    assert other.get(f"/listings/{listing['id']}")["owner"]["avatar_url"] == url
    feed = world.client.get("/api/v1/listings").json()["items"]
    assert [i["owner"]["avatar_url"] for i in feed] == [url]


def test_avatar_change_is_audited(world):
    """Yükleme ve kaldırma denetim kaydına düşer."""
    person = world.person()
    upload(person)
    person.call("DELETE", URL, 200)
    actions = [r[0] for r in world.db.execute("SELECT action FROM audit_logs WHERE action LIKE 'user.avatar%'")]
    assert actions == ["user.avatar_changed", "user.avatar_removed"]


def test_account_deletion_removes_the_avatar_file(world):
    """Hesap kapatılınca profil resmi dosyası silinir ve veritabanında yol kalmaz."""
    person = world.person()
    url = upload(person)["avatar_url"]
    person.post("/auth/me/delete", {"password": PASSWORD}, 204)
    assert world.client.get(url).status_code == 404
    assert world.db.execute("SELECT avatar_path FROM users WHERE id = ?", (person.id,)).fetchone()[0] is None
