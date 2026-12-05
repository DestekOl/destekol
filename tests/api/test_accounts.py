"""Hesap testleri: kayıt, giriş, kilitleme, parola, doğrulama kodları, kimlik, adres, askıya alma ve silme.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from api.config.settings import Settings, SettingsError, validate
from fastapi.testclient import TestClient

from api.main import create_app
from tests.conftest import PASSWORD, code_of

# Sağlama toplamı kuralına uyan (gerçek bir kişiye ait olmayan) deneme numarası.
VALID_TCKN = "10000000146"


def test_settings_refuse_unsafe_configuration(settings):
    """Kısa gizli anahtar, boş pepper veya SMTP'siz canlı ayar reddedilir. Varsayılan ortam production'dır."""
    for bad in (replace(settings, secret_key="short"), replace(settings, identity_pepper=""),
                replace(settings, app_env="production"),
                replace(settings, app_env="production", smtp_host="h", smtp_from="a@b.co")):
        with pytest.raises(SettingsError):
            validate(bad)
    validate(replace(settings, app_env="production", smtp_host="h", smtp_from="a@b.co",
                     required_verifications=("email",)))
    assert Settings().app_env == "production"


def test_web_app_is_served_next_to_the_api(settings, tmp_path):
    """Derlenmiş web klasörü varsa "/" altında sunulur, API yollarını gölgelemez ve önbelleğe takılmaz. Klasör yoksa yalnız API çalışır."""
    web = tmp_path / "web"
    web.mkdir()
    (web / "index.html").write_text("destekol-web", encoding="utf-8")
    with TestClient(create_app(replace(settings, web_dir=web))) as client:
        page = client.get("/")
        assert page.text == "destekol-web" and page.headers["cache-control"] == "no-cache"
        assert client.get("/api/v1/health").json()["status"] == "ok"
        assert client.get("/api/v1/none").status_code == 404
    with TestClient(create_app(replace(settings, web_dir=tmp_path / "none"))) as client:
        assert client.get("/").status_code == 404


def test_register_login_me(world):
    """Kayıt, büyük harfli e-postayla giriş ve /auth/me: ad kısaltılır, parola görünmez, telefon maskelenir."""
    user = world.person(verified=False)
    login = world.client.post("/api/v1/auth/login", json={"email": user.email.upper(), "password": PASSWORD})
    assert login.status_code == 200
    me = user.get("/auth/me")
    assert me["display_name"] == "Ayşe K." and me["can_transact"] is False
    assert "password" not in str(me) and me["phone_masked"].count("*") == 5


def test_passwords_are_salted(world):
    """Aynı parola iki kullanıcıda farklı özet verir (tuzlama) ve özetler scrypt biçimindedir."""
    world.person(verified=False), world.person(verified=False)
    hashes = [r[0] for r in world.db.execute("SELECT password_hash FROM users")]
    assert len(set(hashes)) == 2 and all(h.startswith("scrypt$") for h in hashes)


@pytest.mark.parametrize("change, code", [
    ({"kvkk_consent": False}, 422), ({"email": "notmail"}, 422), ({"phone": "123"}, 422), ({"password": "1"}, 422),
    ({"phone": "02121234567"}, 422), ({"account_type": "ORGANIZATION"}, 422), ({"first_name": " "}, 422),
])
def test_register_rejects(world, change, code):
    """Geçersiz kayıt girdileri (KVKK onaysız, kötü e-posta, kötü telefon, kısa parola, kurum adsız kurum) 422 ile reddedilir."""
    body = {"first_name": "Ali", "last_name": "Can", "email": "a@example.com", "phone": "05320000000",
            "password": PASSWORD, "kvkk_consent": True, **change}
    assert world.client.post("/api/v1/auth/register", json=body).status_code == code


def test_duplicate_email_and_phone_have_their_own_message(world):
    """Kayıtlı e-posta ve telefon, birbirinden ayrı hata kodları döndürür."""
    user = world.person(verified=False)
    base = {"first_name": "Ali", "last_name": "Can", "password": PASSWORD, "kvkk_consent": True}
    same_mail = world.client.post("/api/v1/auth/register", json={**base, "email": user.email, "phone": "05559999999"})
    same_phone = world.client.post("/api/v1/auth/register", json={**base, "email": "z@example.com", "phone": "05320000001"})
    assert (code_of(same_mail), code_of(same_phone)) == ("auth.email_taken", "auth.phone_taken")


def test_organization_account(world):
    """Kurumsal hesabın görünen adı kurum adıdır ve kurum ilan açabilir."""
    org = world.person(account_type="ORGANIZATION", organization_name="Sivas Yardım Derneği")
    assert org.get("/auth/me")["display_name"] == "Sivas Yardım Derneği"
    assert world.listing(org)["owner"]["account_type"] == "ORGANIZATION"


def test_login_is_locked_after_failures_and_hides_unknown_accounts(world):
    """Olmayan hesap ile yanlış parola aynı hatayı verir. Üst üste hatadan sonra doğru parola bile 429 ile kilitlenir."""
    user = world.person(verified=False)

    def attempt(email, password):
        """Verilen e-posta ve parolayla giriş dener."""
        return world.client.post("/api/v1/auth/login", json={"email": email, "password": password})

    assert code_of(attempt("nobody@example.com", "x")) == code_of(attempt(user.email, "x")) == "auth.bad_credentials"
    for _ in range(world.settings.login_max_failures - 1):
        attempt(user.email, "x")
    assert attempt(user.email, PASSWORD).status_code == 429


def test_every_private_route_needs_a_token(world):
    """Herkese açık olarak listelenenler dışındaki her uç nokta, anahtarsız 401 verir (yeni eklenen uç nokta unutulursa bu test yakalar)."""
    public = {("POST", "/auth/register"), ("POST", "/auth/login"), ("POST", "/auth/password/forgot"),
              ("POST", "/auth/password/reset"), ("GET", "/listings"), ("GET", "/listings/{listing_id}"),
              ("GET", "/categories"), ("GET", "/tags"), ("GET", "/safe-points"), ("GET", "/health"), ("GET", "/meta"),
              ("GET", "/users/{user_id}/profile"), ("POST", "/client-errors")}
    checked = 0
    for path, methods in world.app.openapi()["paths"].items():
        for method in methods:
            route = path.removeprefix("/api/v1")
            if (method.upper(), route) in public:
                continue
            url = (path.replace("{channel}", "email").replace("{listing_id}", "1").replace("{request_id}", "1")
                   .replace("{user_id}", "1").replace("{address_id}", "1").replace("{category_id}", "1")
                   .replace("{point_id}", "1").replace("{report_id}", "1").replace("{notification_id}", "1"))
            response = world.client.request(method, url)
            assert response.status_code == 401, (method, path, response.status_code)
            checked += 1
    assert checked > 45


def test_every_admin_route_rejects_members(world):
    """Bütün /admin uç noktaları sıradan üyeye 403 verir."""
    user = world.person(verified=False)
    for path, methods in world.app.openapi()["paths"].items():
        if "/admin/" not in path:
            continue
        for method in methods:
            url = path.removeprefix("/api/v1")
            for name in ("user_id", "listing_id", "category_id", "point_id", "report_id"):
                url = url.replace("{%s}" % name, "1")
            assert user.call(method, url).status_code == 403, (method, path)


def test_password_change_revokes_other_sessions(world):
    """Parola değişince eski oturum anahtarı geçersiz olur, yeni anahtar çalışır."""
    user = world.person(verified=False)
    old = user.token
    user.token = user.post("/auth/password", {"current_password": PASSWORD, "new_password": "Yeni12345"})["access_token"]
    user.get("/auth/me")
    user.token = old
    assert code_of(user.call("GET", "/auth/me", 401)) == "auth.invalid_token"


def test_password_reset(world):
    """Parola sıfırlama: bilinmeyen ve kayıtlı e-posta aynı cevabı alır, yanlış kod ve tekrar kullanılan kod çalışmaz, sıfırlama eski oturumları kapatır."""
    user = world.person(verified=False)

    def post(path, body):
        """Parola sıfırlama uç noktalarına istek yollar."""
        return world.client.post(f"/api/v1/auth/password/{path}", json=body)

    unknown, known = post("forgot", {"email": "nobody@example.com"}), post("forgot", {"email": user.email})
    assert unknown.status_code == known.status_code == 202
    code = known.json()["dev_code"]
    wrong = "000000" if code != "000000" else "111111"
    body = {"email": user.email, "new_password": "Yeni12345"}
    assert code_of(post("reset", {**body, "code": wrong})) == "verify.no_active_code"
    assert post("reset", {**body, "code": code}).status_code == 204
    assert post("reset", {**body, "code": code}).status_code == 400
    assert user.call("GET", "/auth/me").status_code == 401
    assert world.client.post("/api/v1/auth/login", json={"email": user.email, "password": "Yeni12345"}).status_code == 200


def test_codes_expire_lock_and_cannot_be_resent_at_once(world):
    """Kod hemen yeniden istenemez, yanlış deneme hakkı bitince kod kilitlenir, süresi dolan kod kabul edilmez."""
    user = world.person(verified=False)
    code = user.post("/verify/email/send")["dev_code"]
    assert code_of(user.call("POST", "/verify/email/send", 429)) == "verify.too_soon"
    wrong = "000000" if code != "000000" else "111111"
    for left in range(world.settings.code_max_attempts - 1, -1, -1):
        assert str(left) in user.post("/verify/email/confirm", {"code": wrong}, 400)["detail"]
    user.post("/verify/email/confirm", {"code": code}, 429)

    phone = user.post("/verify/phone/send")["dev_code"]
    world.db.execute("UPDATE verification_codes SET expires_at = '2000-01-01T00:00:00.000Z' WHERE channel = 'phone'")
    assert code_of(user.call("POST", "/verify/phone/confirm", 400, json={"code": phone})) == "verify.no_active_code"


def test_dev_code_is_hidden_outside_local(world):
    """Yerel olmayan ortamda cevapta doğrulama kodu dönmez, kod yalnız mail göndericiye gider."""
    class Inbox:
        """Sahte posta kutusu: gönderilen mailleri listeye toplar, gerçek mail atmaz."""
        sent: list = []

        def send(self, to, subject, body):
            """Maili listeye kaydeder."""
            self.sent.append((to, body))

    user = world.person(verified=False)
    world.app.state.services.settings = replace(world.settings, app_env="production")
    world.app.state.services.mailer = Inbox()
    assert user.post("/verify/email/send")["dev_code"] is None
    assert Inbox.sent[0][0] == user.email


def test_changed_contact_must_be_verified_again(world):
    """Telefon veya e-posta değişince doğrulama sıfırlanır, e-posta değişimi mevcut parola ister."""
    user = world.person()
    user.call("PATCH", "/auth/me", 200, json={"phone": "05551112233"})
    me = user.get("/auth/me")
    assert me["verification"]["missing"] == ["phone"] and me["can_transact"] is False
    assert user.call("PATCH", "/auth/me", json={"email": "new@example.com"}).status_code == 422
    user.call("PATCH", "/auth/me", 200, json={"email": "new@example.com", "current_password": PASSWORD})
    assert user.get("/auth/me")["verification"]["email"] is False


def test_student_mail_and_badge(world):
    """Öğrenci e-postası .edu uzantılı ve tekil olmalı. Doğrulanınca öğrenci rozeti verilir."""
    user = world.person()
    assert code_of(user.call("POST", "/verify/edu/send", 422, json={"email": "a@gmail.com"})) == "verify.not_edu"
    code = user.post("/verify/edu/send", {"email": "ogr@cumhuriyet.edu.tr"})["dev_code"]
    user.post("/verify/edu/confirm", {"code": code})
    assert [b["code"] for b in user.get(f"/users/{user.id}/profile")["badges"]] == ["STUDENT"]
    other = world.person()
    assert code_of(other.call("POST", "/verify/edu/send", 409, json={"email": "ogr@cumhuriyet.edu.tr"})) == "verify.edu_taken"


def test_identity_flow_never_stores_the_number(world):
    """Kimlik akışı: sağlama toplamı denetlenir, aynı numara ikinci hesapta kullanılamaz, numara veritabanında hiç yoktur, reddedilen numara serbest kalır, onay kotayı artırır."""
    user, other = world.person(), world.person()
    body = {"tckn": VALID_TCKN, "first_name": "Ayşe", "last_name": "Kaya", "birth_year": 2000}
    assert code_of(user.call("POST", "/identity", 422, json={**body, "tckn": "12345678901"})) == "identity.invalid_tckn"
    user.post("/identity", body)
    assert code_of(other.call("POST", "/identity", 409, json=body)) == "identity.tckn_in_use"
    dump = "\n".join(world.db.iterdump())
    assert VALID_TCKN not in dump
    world.admin.post(f"/admin/identity/{user.id}/review", {"decision": "REJECT", "note": "Okunmuyor"})
    me = user.get("/auth/me")
    assert me["verification"]["identity"] == "REJECTED" and me["identity_note"] == "Okunmuyor"
    other.post("/identity", body)  # reddedilen numara yeniden serbesttir
    world.admin.post(f"/admin/identity/{other.id}/review", {"decision": "APPROVE"})
    assert other.get("/quota")["limit"] == world.settings.weekly_quota_identity
    assert "VERIFIED" in [b["code"] for b in other.get(f"/users/{other.id}/profile")["badges"]]


def test_addresses_have_one_default_and_belong_to_their_owner(world):
    """Kişi başına tek varsayılan adres vardır, aynı başlık tekrar edemez, başkasının adresi silinemez, varsayılan silinince diğeri varsayılan olur."""
    user, other = world.person(), world.person()
    body = {"title": "İş", "city": "Sivas", "district": "Merkez", "latitude": 39.7, "longitude": 37.0, "is_default": True}
    work = user.post("/addresses", body, 201)
    assert [a["is_default"] for a in user.get("/addresses")] == [True, False]
    assert code_of(user.call("POST", "/addresses", 409, json=body)) == "address.title_taken"
    assert other.call("DELETE", f"/addresses/{work['id']}").status_code == 404
    user.call("DELETE", f"/addresses/{work['id']}", 204)
    assert [a["is_default"] for a in user.get("/addresses")] == [True]


def test_suspension_signs_out_and_removes_listings(world):
    """Askıya alma oturumu kapatır, ilanları kaldırır, onaylı talepleri iptal eder. Hesap açılsa bile eski anahtar geçersiz kalır."""
    owner, receiver = world.person(), world.person()
    listing = world.listing(owner, quantity=2)
    request_id = world.approved(owner, receiver, listing)
    world.admin.post(f"/admin/users/{owner.id}/status", {"status": "SUSPENDED", "reason": "test"})
    assert owner.call("GET", "/auth/me").status_code == 403
    assert receiver.get(f"/requests/{request_id}")["status"] == "CANCELLED"
    assert receiver.call("GET", f"/listings/{listing['id']}").status_code == 404
    world.admin.post(f"/admin/users/{owner.id}/status", {"status": "ACTIVE"})
    assert owner.call("GET", "/auth/me").status_code == 401  # eski anahtar ölü kalır


def test_account_deletion_erases_personal_data_but_keeps_history(world):
    """Hesap kapatma kişisel veriyi siler ama tamamlanmış teslimler anonim adla kalır, açık ilanlar kaldırılır."""
    owner, receiver = world.person("Silinecekkişi"), world.person()
    request_id = world.approved(owner, receiver, world.listing(owner))
    world.deliver(owner, receiver, request_id)
    open_listing = world.listing(owner, title="Açık ilan")
    owner.post("/identity", {"tckn": VALID_TCKN, "first_name": "Silinecekkişi", "last_name": "Kaya", "birth_year": 2000})
    owner.post("/auth/me/delete", {"password": "wrong"}, 400)
    owner.post("/auth/me/delete", {"password": PASSWORD}, 204)
    assert owner.call("GET", "/auth/me").status_code == 401
    row = dict(world.db.execute("SELECT * FROM users WHERE id = ?", (owner.id,)).fetchone())
    for table in ("user_verifications", "identity_applications"):
        assert world.db.execute(f"SELECT count(*) FROM {table} WHERE user_id = ?", (owner.id,)).fetchone()[0] == 0
    assert row["first_name"] == "Silinmiş" and row["phone"] is None and owner.email not in str(row)
    assert receiver.get(f"/requests/{request_id}")["status"] == "DELIVERED"
    assert receiver.call("GET", f"/listings/{open_listing['id']}").status_code == 404
    assert receiver.call("GET", f"/users/{owner.id}/profile").status_code == 404
    assert "Silinecekkişi" not in "\n".join(world.db.iterdump())
