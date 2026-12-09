"""İlan testleri: onay akışı, doğrulama, etiket, arama, konum, fotoğraf, kota, süre dolumu ve kategori yönetimi.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from api.main import run_maintenance
from tests.conftest import code_of

# Geçerli PNG imzasıyla başlayan küçük sahte dosya (fotoğraf doğrulamasını geçmek için yeterli).
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 64


def feed(world, **params) -> list[str]:
    """Herkese açık ilan akışını verilen süzgeçlerle çağırır ve başlık listesini döndürür."""
    response = world.client.get("/api/v1/listings", params=params)
    assert response.status_code == 200, response.text
    return [item["title"] for item in response.json()["items"]]


def test_listing_is_hidden_until_approved(world):
    """Onaylanmamış ilan akışta yoktur ve başkasına 404 verir. Ret için gerekçe zorunludur, ikinci onay 409 verir."""
    owner, other = world.person(), world.person()
    listing = world.listing(owner, approve=False)
    assert feed(world) == []
    assert other.call("GET", f"/listings/{listing['id']}").status_code == 404
    assert owner.get(f"/listings/{listing['id']}")["review_status"] == "PENDING"
    world.admin.post(f"/admin/listings/{listing['id']}/review", {"decision": "REJECT"}, 422)
    world.admin.post(f"/admin/listings/{listing['id']}/review", {"decision": "APPROVE"})
    world.admin.post(f"/admin/listings/{listing['id']}/review", {"decision": "APPROVE"}, 409)
    assert feed(world) == ["Matematik kitabı"]
    assert owner.get("/notifications")[0]["kind"] == "listing.approved"


def test_rejected_listing_can_be_fixed_and_resubmitted(world):
    """Reddedilen ilan düzeltilince yeniden onaya girer ve eski ret notu silinir."""
    owner = world.person()
    listing = world.listing(owner, approve=False)
    url = f"/admin/listings/{listing['id']}/review"
    world.admin.post(url, {"decision": "REJECT", "note": "Başlık eksik"})
    fixed = owner.call("PATCH", f"/listings/{listing['id']}", 200, json={"title": "Matematik 101 kitabı"}).json()
    assert fixed["review_status"] == "PENDING" and fixed["review_note"] is None


def test_editing_content_needs_a_new_review_but_quantity_does_not(world):
    """Başlık değişince ilan yeniden onaya girer ve akıştan düşer, yalnız adet değişince onay korunur."""
    owner = world.person()
    listing = world.listing(owner)
    url = f"/listings/{listing['id']}"
    assert owner.call("PATCH", url, 200, json={"quantity": 4}).json()["review_status"] == "APPROVED"
    assert owner.call("PATCH", url, 200, json={"title": "Başka bir şey"}).json()["review_status"] == "PENDING"
    assert feed(world) == []


def test_review_can_be_switched_off(settings):
    """İnceleme ayarı kapalıysa ilan doğrudan onaylı yayına girer."""
    from dataclasses import replace
    from tests.conftest import World
    world = World(replace(settings, review_required=False))
    assert world.listing(world.person(), approve=False)["review_status"] == "APPROVED"
    assert feed(world) == ["Matematik kitabı"]
    world.db.close()


def test_unverified_account_cannot_post(world):
    """Doğrulaması eksik hesap ilan açamaz (403)."""
    user = world.person(verified=False)
    body = {"kind": "OFFER", "category": "BOOK", "title": "Kitap", "address_id": 1}
    assert code_of(user.call("POST", "/listings", 403, json=body)) == "verify.required"


@pytest.mark.parametrize("change, status", [
    ({"quantity": 0}, 422), ({"quantity": -5}, 422), ({"quantity": 101}, 422), ({"title": "   "}, 422),
    ({"category": "NOPE"}, 422), ({"condition": "BROKEN"}, 422), ({"kind": "SELL"}, 422), ({"address_id": 999}, 404),
    ({"category": "FOOD"}, 422), ({"expires_at": "2000-01-01T00:00:00Z"}, 422), ({"expires_at": "2999-01-01T00:00:00"}, 422),
    ({"tags": [{"key": "a:b", "value": "x"}]}, 422), ({"tags": [{"key": " ", "value": "x"}]}, 422),
])
def test_bad_listing_input(world, change, status):
    """Hatalı ilan girdileri reddedilir: sınır dışı adet, boş başlık, bilinmeyen kategori, saat dilimsiz bitiş zamanı, iki noktalı etiket anahtarı."""
    owner = world.person()
    body = {"kind": "OFFER", "category": "BOOK", "title": "Kitap", "address_id": owner.address_id, **change}
    owner.call("POST", "/listings", status, json=body)


def test_food_is_short_lived(world):
    """Yemek ilanı kısa ömürlüdür ve durum (condition) taşımaz."""
    owner = world.person()
    listing = world.listing(owner, category="FOOD", hygiene_confirmed=True, condition="NEW")
    lifetime = datetime.fromisoformat(listing["expires_at"]) - datetime.now(timezone.utc)
    assert lifetime < timedelta(hours=world.settings.perishable_ttl_hours, minutes=1)
    assert listing["condition"] is None


def test_tags_are_multivalued_and_searchable(world):
    """Etiketler küçük harfe çevrilir, tekilleştirilir, çok değerli olabilir. Filtre ve metin aramasında bulunur, öneri listesinde kullanım sayısı görünür."""
    owner = world.person()
    tags = [{"key": "Renk", "value": "Siyah"}, {"key": "renk", "value": " BEYAZ "}, {"key": "Beden", "value": "XL"},
            {"key": "renk", "value": "siyah"}]
    coat = world.listing(owner, category="TEXTILE", title="Mont", tags=tags)
    world.listing(owner, category="TEXTILE", title="Kazak", tags=[{"key": "renk", "value": "siyah"}])
    assert coat["tags"] == [{"key": "beden", "value": "xl"}, {"key": "renk", "value": "beyaz"},
                            {"key": "renk", "value": "siyah"}]
    assert feed(world, tag="renk:siyah") == ["Kazak", "Mont"]
    assert feed(world, tag=["renk:siyah", "Beden:XL"]) == ["Mont"]
    assert feed(world, q="beyaz") == ["Mont"]
    top = world.client.get("/api/v1/tags", params={"category": "TEXTILE", "key": "renk"}).json()
    assert top[0] == {"key": "renk", "value": "siyah", "uses": 2}
    assert world.db.execute("SELECT count(*) FROM tags").fetchone()[0] == 3
    assert owner.call("PATCH", f"/listings/{coat['id']}", 200, json={"tags": []}).json()["tags"] == []


def test_too_many_tags_are_rejected(world):
    """Etiket üst sınırı aşılırsa ilan reddedilir."""
    owner = world.person()
    tags = [{"key": "k", "value": str(n)} for n in range(world.settings.max_tags_per_listing + 1)]
    body = {"kind": "OFFER", "category": "BOOK", "title": "Kitap", "address_id": owner.address_id, "tags": tags}
    assert code_of(owner.call("POST", "/listings", 422, json=body)) == "listing.too_many_tags"


def test_search_filters_and_turkish_letters(world):
    """Arama Türkçe harflere duyarlıdır (I ve İ), % işareti düz karakter sayılır, kategori, tür, şehir ve sayfalama çalışır."""
    owner = world.person()
    world.listing(owner, title="IŞIKLI İSTANBUL lambası", category="TECH")
    world.listing(owner, title="%100 pamuk", category="TEXTILE")
    assert feed(world, q="ışıklı istanbul") == ["IŞIKLI İSTANBUL lambası"]
    assert feed(world, q="%") == ["%100 pamuk"]
    assert feed(world, category="TECH") == ["IŞIKLI İSTANBUL lambası"]
    assert feed(world, kind="NEED") == [] and feed(world, city="Ankara") == []
    assert feed(world, limit=1, offset=1) == ["IŞIKLI İSTANBUL lambası"]


def test_location_is_rounded_for_others_and_radius_works(world):
    """Konum sahibine tam, diğerlerine yuvarlanmış görünür. Yarıçap araması yakın ilanı bulur, uzağı eler."""
    owner, other = world.person(), world.person()
    listing = world.listing(owner)
    url = f"/listings/{listing['id']}"
    assert owner.get(url)["latitude"] == 39.75451 and owner.get(url)["approximate"] is False
    assert other.get(url)["latitude"] == 39.75 and other.get(url)["approximate"] is True
    assert feed(world, lat=39.75, lon=37.03, radius_km=5) == ["Matematik kitabı"]
    assert feed(world, lat=41.0, lon=29.0, radius_km=50) == []


def test_only_the_owner_changes_a_listing(world):
    """Başkasının ilanını düzenleme, kapatma ve fotoğraf yükleme 403 verir."""
    owner, other = world.person(), world.person()
    listing = world.listing(owner)
    for method, path, kwargs in (("PATCH", "", {"json": {"title": "Çalındı"}}), ("POST", "/close", {}),
                                 ("POST", "/photo", {"files": {"photo": ("a.png", PNG)}})):
        assert other.call(method, f"/listings/{listing['id']}{path}", **kwargs).status_code == 403


def test_quantity_cannot_drop_below_reserved(world):
    """İlan adedi onaylı taleplerin altına indirilemez. Adet tam ayrılana inerse ilan tükenir, artırılırsa yeniden açılır."""
    owner, receiver = world.person(), world.person()
    listing = world.listing(owner, quantity=5)
    world.approved(owner, receiver, listing, 3)
    url = f"/listings/{listing['id']}"
    assert code_of(owner.call("PATCH", url, 409, json={"quantity": 2})) == "listing.quantity_below_reserved"
    full = owner.call("PATCH", url, 200, json={"quantity": 3}).json()
    assert (full["remaining_quantity"], full["status"]) == (0, "EXHAUSTED")
    more = owner.call("PATCH", url, 200, json={"quantity": 6}).json()
    assert (more["remaining_quantity"], more["status"]) == (3, "ACTIVE")


def test_photo_is_checked_by_content(world):
    """Fotoğraf dosya adına değil içeriğe bakılarak doğrulanır, büyük dosya reddedilir, dosya adı sunucuda rastgele üretilir, değişen eski fotoğraf silinir."""
    owner = world.person()
    listing = world.listing(owner)
    url = f"/listings/{listing['id']}/photo"
    assert owner.call("POST", url, files={"photo": ("a.png", b"<script>")}).status_code == 415
    big = PNG + b"0" * world.settings.max_upload_bytes
    assert owner.call("POST", url, files={"photo": ("a.png", big)}).status_code == 413
    first = owner.call("POST", url, 200, files={"photo": ("../../evil.exe", PNG)}).json()["photo_url"]
    second = owner.call("POST", url, 200, files={"photo": ("a.png", PNG)}).json()["photo_url"]
    assert "evil" not in first and world.client.get(second).status_code == 200
    assert world.client.get(first).status_code == 404  # değişen eski dosya silinmiştir


def test_uploads_are_readable_from_any_origin(world):
    """Fotoğraf CORS ve CORP başlıklarıyla gelir, Origin göndermeyen istekte de (Cloudflare önbelleği bu kopyayı herkese verir)."""
    owner = world.person()
    url = owner.call("POST", f"/listings/{world.listing(owner)['id']}/photo", 200,
                     files={"photo": ("a.png", PNG)}).json()["photo_url"]
    for headers in ({}, {"Origin": "https://baska.example"}):
        response = world.client.get(url, headers=headers)
        assert response.headers["access-control-allow-origin"] == "*"
        assert response.headers["cross-origin-resource-policy"] == "cross-origin"


def test_weekly_quota_limits_asking_not_giving(world):
    """Haftalık kota ihtiyaç ilanını sınırlar, bağış ilanı varsayılan olarak sınırsızdır (0012 tohumu). Süre geçince hak yenilenir."""
    user = world.person()
    for n in range(3):
        world.listing(user, kind="NEED", title=f"İhtiyaç {n}")
    assert user.get("/quota")["request"]["remaining"] == 0
    body = {"kind": "NEED", "category": "BOOK", "title": "Bir tane daha", "address_id": user.address_id}
    assert code_of(user.call("POST", "/listings", 429, json=body)) == "quota.exceeded"
    world.listing(user, title="Bağış serbest")
    world.db.execute("UPDATE quota_uses SET created_at = '2000-01-01T00:00:00.000Z'")
    user.post("/listings", body, 201)


def test_open_listing_limit(world):
    """Aynı anda açık tutulabilecek ilan sayısının üst sınırı vardır."""
    owner = world.person()
    for n in range(world.settings.max_open_listings):
        world.listing(owner, title=f"Kitap {n}", approve=False)
    body = {"kind": "OFFER", "category": "BOOK", "title": "Fazla", "address_id": owner.address_id}
    assert code_of(owner.call("POST", "/listings", 409, json=body)) == "listing.too_many_open"


def test_expiry_ends_pending_requests_only(world):
    """Süresi dolan ilanda bekleyen talepler reddedilir, onaylı anlaşma geçerli kalır ve teslim edilebilir."""
    owner, waiting, agreed = world.person(), world.person(), world.person()
    listing = world.listing(owner, quantity=3)
    pending, approved = world.request(waiting, listing), world.approved(owner, agreed, listing)
    world.db.execute("UPDATE listings SET expires_at = '2000-01-01T00:00:00.000Z'")
    run_maintenance(world.app.state.services)
    assert owner.get(f"/listings/{listing['id']}")["status"] == "EXPIRED"
    assert waiting.get(f"/requests/{pending}")["status"] == "REJECTED"
    assert world.deliver(owner, agreed, approved)["status"] == "DELIVERED"


def test_close_and_admin_remove(world):
    """Sahibi ilanı kapatabilir (ikinci kez 409). Yönetici kaldırınca onaylı talepler gerekçeyle iptal olur."""
    owner, receiver = world.person(), world.person()
    closed, removed = world.listing(owner), world.listing(owner)
    request_id = world.approved(owner, receiver, removed)
    owner.post(f"/listings/{closed['id']}/close")
    owner.post(f"/listings/{closed['id']}/close", expect=409)
    world.admin.post(f"/admin/listings/{removed['id']}/remove", {"reason": "Uygunsuz"})
    assert receiver.get(f"/requests/{request_id}")["status_reason"] == "LISTING_REMOVED"
    assert feed(world) == []


def test_categories_are_managed_by_admin(world):
    """Yönetici kategori ekler (tekrar 409), pasife alınan kategori listeden kalkar ve o kategoriye ilan açılamaz."""
    body = {"code": "TOY", "name": "Oyuncak"}
    created = world.admin.post("/admin/categories", body, 201)
    assert code_of(world.admin.call("POST", "/admin/categories", 409, json=body)) == "category.taken"
    owner = world.person()
    world.listing(owner, category="TOY")
    world.admin.call("PUT", f"/admin/categories/{created['id']}", 200, json={**body, "active": False})
    assert "TOY" not in [c["code"] for c in world.client.get("/api/v1/categories").json()]
    bad = {"kind": "OFFER", "category": "TOY", "title": "Oyuncak", "address_id": owner.address_id}
    assert owner.call("POST", "/listings", json=bad).status_code == 422


def test_condition_follows_the_category_flag(world):
    """uses_condition=false olan kategoride durum NULL saklanır (gönderilen değer yok sayılır), true olanda korunur ve bayrak yönetici uçlarından gidip gelir."""
    body = {"code": "SAPLING", "name": "Fidan", "uses_condition": False}
    created = world.admin.post("/admin/categories", body, 201)
    assert created["uses_condition"] is False
    owner = world.person()
    plain = world.listing(owner, category="SAPLING", condition="NEW")
    assert plain["condition"] is None
    assert world.listing(owner, category="BOOK", condition="NEW")["condition"] == "NEW"
    # Sınıf kategorisinde durum zorunlu değildir: gönderilmezse NULL kalır.
    assert world.listing(owner, category="BOOK")["condition"] is None
    # Düzenleme de bayrağa uyar: durum kullanmayan kategoride güncelleme değeri yazmaz.
    assert owner.call("PATCH", f"/listings/{plain['id']}", 200, json={"condition": "USED"}).json()["condition"] is None
    world.admin.call("PUT", f"/admin/categories/{created['id']}", 200, json={**body, "uses_condition": True})
    meta = {c["code"]: c["uses_condition"] for c in world.client.get("/api/v1/meta").json()["categories"]}
    assert meta["SAPLING"] is True and meta["FOOD"] is False and meta["BOOK"] is True


def test_unlimited_is_for_offers_only(world):
    """Sınırsız adet yalnız bağış ilanında olur (Q23): ihtiyaç ilanında 422, bağışta kabul edilir ve sahibi adedi değiştirmeye çalışsa da sınırsız kalır."""
    owner = world.person()
    body = {"kind": "NEED", "category": "BOOK", "title": "Kitap lazım", "address_id": owner.address_id, "unlimited": True}
    assert code_of(owner.call("POST", "/listings", 422, json=body)) == "listing.unlimited_offer_only"
    listing = world.listing(owner, unlimited=True, quantity=3)
    assert listing["unlimited"] is True
    patched = owner.call("PATCH", f"/listings/{listing['id']}", 200, json={"quantity": 2}).json()
    assert patched["unlimited"] is True and patched["status"] == "ACTIVE"
