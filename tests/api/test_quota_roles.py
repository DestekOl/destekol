"""Q30-Q32: yönetici ayarlı haftalık limitler, rol verme/alma ve yönetici rozeti."""
from __future__ import annotations

import json

import pytest

from api.services import roles
from tests.conftest import code_of


def cell(account_type: str, action: str, weekly_limit):
    """Limit matrisinin bir hücresi (PUT gövdesi için)."""
    return {"account_type": account_type, "action": action, "weekly_limit": weekly_limit}


def audit_rows(world, action: str) -> list[dict]:
    """Verilen olay türündeki denetim satırları (ayrıntı çözülmüş), eskiden yeniye."""
    rows = world.db.execute("SELECT actor_id, detail FROM audit_logs WHERE action = ? ORDER BY id", (action,)).fetchall()
    return [{"actor_id": r[0], **json.loads(r[1])} for r in rows]


# --- Q30: limitler ---

def test_seed_matches_old_behaviour_and_donation_is_unlimited(world):
    """Tohum: isteme 3 (kimlikle +3), bağış sınırsız. Kullanıcı kotası ve /meta aynı değerleri gösterir."""
    user = world.person()
    quota = user.get("/quota")
    assert quota["request"]["limit"] == 3 and quota["request"]["unlimited"] is False
    assert quota["donation"]["unlimited"] is True and quota["donation"]["limit"] is None
    assert quota["donation"]["remaining"] is None
    rules = user.get("/meta")["rules"]
    assert rules["weekly_quota"] == {"INDIVIDUAL": {"DONATION": None, "REQUEST": 3},
                                     "ORGANIZATION": {"DONATION": None, "REQUEST": 3}}
    assert rules["quota_identity_bonus"] == 3


def test_limits_are_admin_only_and_validated(world):
    """Yönetici olmayan 403 alır; aralık dışı, kopya hücre ve bilinmeyen değer 422 verir."""
    user = world.person()
    user.call("GET", "/admin/quota-limits", 403)
    user.call("PUT", "/admin/quota-limits", 403, json={"identity_bonus": 1})
    admin = world.admin
    current = admin.get("/admin/quota-limits")
    assert len(current["limits"]) == 4 and current["identity_bonus"] == 3
    for body in ({"limits": [cell("INDIVIDUAL", "REQUEST", -1)]}, {"limits": [cell("INDIVIDUAL", "REQUEST", 1001)]},
                 {"limits": [cell("INDIVIDUAL", "REQUEST", 1), cell("INDIVIDUAL", "REQUEST", 2)]},
                 {"limits": [cell("COMPANY", "REQUEST", 1)]}, {"limits": [cell("INDIVIDUAL", "SWAP", 1)]},
                 {"identity_bonus": -1}, {"identity_bonus": 1001}):
        admin.call("PUT", "/admin/quota-limits", 422, json=body)
    assert admin.get("/admin/quota-limits") == current


def test_limit_update_is_audited_and_changes_enforcement_per_action(world):
    """Kişisel isteme limiti 1 yapılınca ikinci istek 429 olur; kurumsal etkilenmez. Bağış limiti ayrı sayılır. Değişiklik denetlenir."""
    admin = world.admin
    result = admin.call("PUT", "/admin/quota-limits", 200, json={
        "limits": [cell("INDIVIDUAL", "REQUEST", 1), cell("INDIVIDUAL", "DONATION", 2)], "identity_bonus": 0}).json()
    assert {(c["account_type"], c["action"]): c["weekly_limit"] for c in result["limits"]}[("INDIVIDUAL", "REQUEST")] == 1
    row = audit_rows(world, "quota.limits_changed")[0]
    assert row["actor_id"] == admin.id
    assert {"account_type": "INDIVIDUAL", "action": "REQUEST", "from": 3, "to": 1} in row["changes"]
    assert {"identity_bonus": True, "from": 3, "to": 0} in row["changes"]
    # Değişmeyen istek denetim satırı eklemez.
    admin.call("PUT", "/admin/quota-limits", 200, json={"limits": [cell("INDIVIDUAL", "REQUEST", 1)]})
    assert len(audit_rows(world, "quota.limits_changed")) == 1

    owner, user = world.person(), world.person()
    org = world.person(account_type="ORGANIZATION", organization_name="Kızılay Şubesi")
    offers = [world.listing(owner, title=f"Kitap {n}") for n in range(2)]
    world.request(user, offers[0])
    assert code_of(user.call("POST", f"/listings/{offers[1]['id']}/requests", 429, json={})) == "quota.exceeded"
    world.request(org, offers[0])
    world.request(org, offers[1])  # kurumsal limit 3
    # İsteme kullanımı bağış hakkını düşürmez, bağış ilanı bağış hakkından düşer (limit 2, owner 2 ilan açtı).
    quota = owner.get("/quota")
    assert quota["donation"]["used"] == 2 and quota["donation"]["remaining"] == 0 and quota["request"]["used"] == 0
    body = {"kind": "OFFER", "category": "BOOK", "title": "Üçüncü bağış", "quantity": 1, "address_id": owner.address_id}
    assert code_of(owner.call("POST", "/listings", 429, json=body)) == "quota.donation_exceeded"


def test_zero_blocks_and_null_is_unlimited(world):
    """0 işlemi kapatır (429), boş değer (sınırsız) sayaç tutmadan serbest bırakır ve limit geri konunca eski kullanım sayılır."""
    admin, user = world.admin, world.person()
    admin.call("PUT", "/admin/quota-limits", 200, json={"limits": [cell("INDIVIDUAL", "REQUEST", 0)]})
    q = user.get("/quota")["request"]
    assert q["limit"] == 0 and q["remaining"] == 0 and q["unlimited"] is False
    body = {"kind": "NEED", "category": "BOOK", "title": "İhtiyaç", "address_id": user.address_id}
    assert code_of(user.call("POST", "/listings", 429, json=body)) == "quota.exceeded"

    admin.call("PUT", "/admin/quota-limits", 200, json={"limits": [cell("INDIVIDUAL", "REQUEST", None)]})
    for n in range(5):
        user.post("/listings", {**body, "title": f"İhtiyaç {n}"}, 201)
    q = user.get("/quota")["request"]
    assert q["unlimited"] is True and q["limit"] is None and q["remaining"] is None and q["used"] == 5
    # Sınırsız iken de kullanım yazılmıştı: limit 4 konunca kota dolu görünür.
    admin.call("PUT", "/admin/quota-limits", 200, json={"limits": [cell("INDIVIDUAL", "REQUEST", 4)]})
    q = user.get("/quota")["request"]
    assert q["used"] == 5 and q["remaining"] == 0 and q["next_slot_at"] is not None


def test_identity_bonus_applies_to_numbers_not_to_unlimited(world):
    """Kimlik bonusu sayılı limite eklenir; sınırsız limit sınırsız kalır."""
    admin, user = world.admin, world.person()
    admin.call("PUT", "/admin/quota-limits", 200, json={"identity_bonus": 5})
    user.post("/identity", {"tckn": "10000000146", "first_name": "Ayşe", "last_name": "Kaya", "birth_year": 1990})
    admin.post(f"/admin/identity/{user.id}/review", {"decision": "APPROVE"})
    quota = user.get("/quota")
    assert quota["request"]["limit"] == 8 and quota["donation"]["unlimited"] is True


# --- Q31: rol ---

def test_admin_grants_and_revokes_role_with_audit(world):
    """Yönetici başkasını yönetici yapar ve geri alır; denetim satırlarında actor_id işlemi yapan yöneticidir. Yeni yönetici yönetici uç noktalarına girer."""
    admin, user = world.admin, world.person("Mehmet")
    user.call("GET", "/admin/users", 403)
    user.call("POST", f"/admin/users/{user.id}/role", 403, json={"role": "ADMIN"})
    assert admin.post(f"/admin/users/{user.id}/role", {"role": "ADMIN"})["role"] == "ADMIN"
    user.call("GET", "/admin/users", 200)
    grant = audit_rows(world, "user.role_granted")[0]
    assert grant["actor_id"] == admin.id and grant["target_id"] == user.id and grant["role"] == "ADMIN"
    # Yeni yönetici eskisini düşürebilir; son yönetici kalan düşürülemez.
    assert user.post(f"/admin/users/{admin.id}/role", {"role": "USER"})["role"] == "USER"
    revoke = audit_rows(world, "user.role_revoked")[0]
    assert revoke["actor_id"] == user.id and revoke["target_id"] == admin.id
    admin.call("GET", "/admin/users", 403)


def test_last_admin_and_self_revoke_are_protected(world):
    """Yönetici kendi yetkisini kaldıramaz; askıdaki hesap yönetici yapılamaz; son etkin yönetici paylaşılan kuralla da korunur; zaten yönetici olana verme denetim satırı eklemez."""
    admin, other, suspended = world.admin, world.person(), world.person()
    assert code_of(admin.call("POST", f"/admin/users/{admin.id}/role", 409, json={"role": "USER"})) == "user.role_self_revoke"
    admin.post(f"/admin/users/{suspended.id}/status", {"status": "SUSPENDED"})
    assert code_of(admin.call("POST", f"/admin/users/{suspended.id}/role", 409, json={"role": "ADMIN"})) == "user.role_inactive"
    admin.post(f"/admin/users/{other.id}/role", {"role": "ADMIN"})
    assert admin.post(f"/admin/users/{other.id}/role", {"role": "ADMIN"})["role"] == "ADMIN"
    assert len(audit_rows(world, "user.role_granted")) == 1
    assert code_of(admin.call("POST", "/admin/users/99999/role", 404, json={"role": "ADMIN"})) == "user.not_found"
    # Ortak kural (bakım paneliyle aynı kod): tek etkin yönetici kalınca düşürülemez.
    world.db.execute("UPDATE users SET status = 'SUSPENDED' WHERE id = ?", (other.id,))
    with pytest.raises(roles.RoleChangeError, match="last_admin"):
        roles.change(world.db, admin.id, False, None, None)


# --- Q32: rozet ---

def test_admin_badge_in_profile_listing_owner_and_me(world):
    """Yönetici bayrağı herkese açık profilde, ilan sahibinde ve kendi hesabında görünür; sıradan kullanıcıda yanlıştır."""
    admin, user = world.admin, world.person()
    listing = world.listing(admin, title="Yönetici ilanı")
    other = world.listing(user, title="Sıradan ilan")
    assert admin.get(f"/users/{admin.id}/profile")["user"]["is_admin"] is True
    assert user.get(f"/users/{user.id}/profile")["user"]["is_admin"] is False
    assert user.get(f"/listings/{listing['id']}")["owner"]["is_admin"] is True
    assert user.get(f"/listings/{other['id']}")["owner"]["is_admin"] is False
    assert admin.get("/auth/me")["role"] == "ADMIN" and user.get("/auth/me")["role"] == "USER"
