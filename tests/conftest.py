"""Ortak test düzeneği: ayarlar, "dünya" ve yardımcı kişi nesneleri.

Testler gerçek istemciler gibi yalnız API üzerinden veri kurar (kayıt, doğrulama, ilan, talep). Böylece her test hem
uç noktaları hem de trigger'ları birlikte sınar. Her test kendi geçici veritabanını kullanır, testler birbirini etkilemez.
"""
from __future__ import annotations

import itertools
from dataclasses import replace

import pytest
from fastapi.testclient import TestClient

from api.config.settings import Settings
from api.core.database import connect
from api.main import create_app

# Testlerde kullanılan ortak parola (8 karakter şartını sağlar).
PASSWORD = "Test12345"


@pytest.fixture
def settings(tmp_path) -> Settings:
    """Her test için geçici klasörde, local ortam ayarlı, boş bir veritabanı kullanan ayar kümesi."""
    return replace(Settings(), app_env="local", database_path=tmp_path / "test.db", upload_dir=tmp_path / "uploads",
                   secret_key="s" * 40, identity_pepper="p" * 40)


class Person:
    """Giriş yapmış tek bir istemci: kendi oturum anahtarıyla istek yollayan kısayollar."""

    def __init__(self, client: TestClient, token: str, user: dict) -> None:
        """İstemciyi, oturum anahtarını ve kullanıcı bilgisini saklar."""
        self._client, self.token, self.id, self.email = client, token, user["id"], user["email"]
        self.address_id: int | None = None

    def call(self, method: str, path: str, expect: int | None = None, **kwargs):
        """Kişinin oturum anahtarıyla bir istek yollar. expect verilmişse durum kodunu doğrular."""
        response = self._client.request(method, f"/api/v1{path}", headers={"Authorization": f"Bearer {self.token}"},
                                        **kwargs)
        if expect is not None:
            assert response.status_code == expect, response.text
        return response

    def get(self, path: str, expect: int = 200, **kwargs):
        """GET isteği yollar, beklenen durumu doğrular ve JSON cevabı döndürür."""
        return self.call("GET", path, expect, **kwargs).json()

    def post(self, path: str, body: dict | None = None, expect: int = 200):
        """POST isteği yollar, beklenen durumu doğrular ve (varsa) JSON cevabı döndürür."""
        response = self.call("POST", path, expect, json=body or {})
        return response.json() if response.content else None


class World:
    """Kişi, ilan ve talepleri gerçek istemciler gibi API üzerinden kurar. Doğrudan veritabanına yazmak yalnız gerekli yerlerde yapılır."""

    def __init__(self, settings: Settings) -> None:
        """Ayarlardan uygulamayı ve test istemcisini kurar, ayrıca doğrudan veritabanı bağlantısı açar."""
        self.settings = settings
        self.app = create_app(settings)
        self.client = TestClient(self.app)
        # Her kişiye benzersiz e-posta ve telefon üretmek için sayaç.
        self._numbers = itertools.count(1)
        # Testin doğrudan SQL ile bakması veya durumu değiştirmesi için ayrı bir bağlantı.
        self.db = connect(settings.database_path)
        self._admin: Person | None = None

    def person(self, first_name: str = "Ayşe", verified: bool = True, **extra) -> Person:
        """API üzerinden yeni bir kişi kaydeder. verified=True ise e-posta ve telefonunu doğrular ve bir adres ekler (ilan açabilsin diye)."""
        n = next(self._numbers)
        body = {"first_name": first_name, "last_name": "Kaya", "email": f"user{n}@example.com",
                "phone": f"0532{n:07d}", "password": PASSWORD, "kvkk_consent": True, **extra}
        response = self.client.post("/api/v1/auth/register", json=body)
        assert response.status_code == 201, response.text
        person = Person(self.client, response.json()["access_token"], response.json()["user"])
        if verified:
            for channel in ("email", "phone"):
                code = person.post(f"/verify/{channel}/send")["dev_code"]
                person.post(f"/verify/{channel}/confirm", {"code": code})
            person.address_id = person.post("/addresses", {
                "title": "Ev", "city": "Sivas", "district": "Merkez", "latitude": 39.75451, "longitude": 37.02623,
            }, 201)["id"]
        return person

    @property
    def admin(self) -> Person:
        """İlk çağrıda kaydedilen ve veritabanında yönetici rolü verilen kişi. Sonraki çağrılarda aynı kişi döner."""
        if self._admin is None:
            self._admin = self.person("Yönetici")
            # Yönetici rolünü API vermez (güvenlik gereği), bu yüzden veritabanında elle verilir.
            self.db.execute("UPDATE users SET role = 'ADMIN' WHERE id = ?", (self._admin.id,))
        return self._admin

    def listing(self, owner: Person, approve: bool = True, **extra) -> dict:
        """Verilen kişi adına ilan açar. approve=True ise yönetici onaylar, yani ilan yayına girer."""
        body = {"kind": "OFFER", "category": "BOOK", "title": "Matematik kitabı", "quantity": 1,
                "address_id": owner.address_id, **extra}
        listing = owner.post("/listings", body, 201)
        if approve:
            listing = self.admin.post(f"/admin/listings/{listing['id']}/review", {"decision": "APPROVE"})
        return listing

    def request(self, who: Person, listing: dict, quantity: int = 1) -> int:
        """Bir ilana talep gönderir ve talep id'sini döndürür."""
        return who.post(f"/listings/{listing['id']}/requests", {"quantity": quantity}, 201)["id"]

    def approved(self, owner: Person, who: Person, listing: dict, quantity: int = 1) -> int:
        """Talep gönderir ve ilan sahibine onaylatır. Teslim kodu bu aşamada oluşur."""
        request_id = self.request(who, listing, quantity)
        owner.post(f"/requests/{request_id}/decision", {"decision": "APPROVE"})
        return request_id

    def deliver(self, giver: Person, receiver: Person, request_id: int) -> dict:
        """Alanın gösterdiği QR'ı vereni okutarak teslimi tamamlar."""
        payload = receiver.get(f"/requests/{request_id}/handover")["payload"]
        return giver.post("/handover", {"code": payload})

    def safe_point(self, name: str = "Karakol", lat: float = 39.75, lon: float = 37.02) -> int:
        """Yönetici olarak bir güvenli nokta ekler ve id'sini döndürür."""
        return self.admin.post("/admin/safe-points", {
            "name": name, "type": "POLICE", "city": "Sivas", "district": "Merkez", "address": "İstasyon Cd.",
            "latitude": lat, "longitude": lon}, 201)["id"]


@pytest.fixture
def world(settings) -> World:
    """Test dünyasını kurar. Test bittikten sonra veritabanının değişmezlerini (stok ve sayaç tutarlılığı, yabancı anahtarlar) denetler."""
    world = World(settings)
    yield world
    # Her testin sonunda veritabanının kendi değişmezleri doğrulanır: stok ve sayaç kayması yok, yabancı anahtar bozulması yok.
    assert world.db.execute("SELECT * FROM v_stock_drift").fetchall() == []
    assert world.db.execute("SELECT * FROM v_counter_drift").fetchall() == []
    assert world.db.execute("PRAGMA foreign_key_check").fetchall() == []
    world.db.close()


def code_of(response) -> str:
    """Hata cevabının makine okunur hata kodunu (ör. auth.email_taken) döndürür."""
    return response.json()["code"]
