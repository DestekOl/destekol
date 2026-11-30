from __future__ import annotations

import itertools
from dataclasses import replace

import pytest
from fastapi.testclient import TestClient

from api.config.settings import Settings
from api.core.database import connect
from api.main import create_app

PASSWORD = "Test12345"


@pytest.fixture
def settings(tmp_path) -> Settings:
    return replace(Settings(), app_env="local", database_path=tmp_path / "test.db", upload_dir=tmp_path / "uploads",
                   secret_key="s" * 40, identity_pepper="p" * 40)


class Person:
    """One signed-in client."""

    def __init__(self, client: TestClient, token: str, user: dict) -> None:
        self._client, self.token, self.id, self.email = client, token, user["id"], user["email"]
        self.address_id: int | None = None

    def call(self, method: str, path: str, expect: int | None = None, **kwargs):
        response = self._client.request(method, f"/api/v1{path}", headers={"Authorization": f"Bearer {self.token}"},
                                        **kwargs)
        if expect is not None:
            assert response.status_code == expect, response.text
        return response

    def get(self, path: str, expect: int = 200, **kwargs):
        return self.call("GET", path, expect, **kwargs).json()

    def post(self, path: str, body: dict | None = None, expect: int = 200):
        response = self.call("POST", path, expect, json=body or {})
        return response.json() if response.content else None


class World:
    """Builds people and listings the way real clients do: through the API."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.app = create_app(settings)
        self.client = TestClient(self.app)
        self._numbers = itertools.count(1)
        self.db = connect(settings.database_path)
        self._admin: Person | None = None

    def person(self, first_name: str = "Ayşe", verified: bool = True, **extra) -> Person:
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
        if self._admin is None:
            self._admin = self.person("Yönetici")
            self.db.execute("UPDATE users SET role = 'ADMIN' WHERE id = ?", (self._admin.id,))
        return self._admin

    def listing(self, owner: Person, approve: bool = True, **extra) -> dict:
        body = {"kind": "OFFER", "category": "BOOK", "title": "Matematik kitabı", "quantity": 1,
                "address_id": owner.address_id, **extra}
        listing = owner.post("/listings", body, 201)
        if approve:
            listing = self.admin.post(f"/admin/listings/{listing['id']}/review", {"decision": "APPROVE"})
        return listing

    def request(self, who: Person, listing: dict, quantity: int = 1) -> int:
        return who.post(f"/listings/{listing['id']}/requests", {"quantity": quantity}, 201)["id"]

    def approved(self, owner: Person, who: Person, listing: dict, quantity: int = 1) -> int:
        request_id = self.request(who, listing, quantity)
        owner.post(f"/requests/{request_id}/decision", {"decision": "APPROVE"})
        return request_id

    def deliver(self, giver: Person, receiver: Person, request_id: int) -> dict:
        payload = receiver.get(f"/requests/{request_id}/handover")["payload"]
        return giver.post("/handover", {"code": payload})

    def safe_point(self, name: str = "Karakol", lat: float = 39.75, lon: float = 37.02) -> int:
        return self.admin.post("/admin/safe-points", {
            "name": name, "type": "POLICE", "city": "Sivas", "district": "Merkez", "address": "İstasyon Cd.",
            "latitude": lat, "longitude": lon}, 201)["id"]


@pytest.fixture
def world(settings) -> World:
    world = World(settings)
    yield world
    # The database's own invariants must hold after every single test.
    assert world.db.execute("SELECT * FROM v_stock_drift").fetchall() == []
    assert world.db.execute("SELECT * FROM v_counter_drift").fetchall() == []
    assert world.db.execute("PRAGMA foreign_key_check").fetchall() == []
    world.db.close()


def code_of(response) -> str:
    return response.json()["code"]
