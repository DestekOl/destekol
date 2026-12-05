"""Kullanıcı arama ve yönetici rolü verme/alma (tools/make_admin.py'nin yerini alır). Her değişiklik denetim kaydına yazılır.

Denetim kaydı actor_id sütunu kişi gerektirir ya da boş olabilir (sistem olayı). Panelde oturum açan bir "kullanıcı"
yoktur, bu yüzden actor_id boş bırakılır ve ayrıntıya {"actor": "maintenance-panel"} yazılır.
"""
from __future__ import annotations

from sqlite3 import Connection

from api.core import database as db
from api.core.text import fold, like_pattern
from api.repositories import audit as audit_repo

ACTOR = "maintenance-panel"
PANEL_IP = "127.0.0.1"
SEARCH_LIMIT = 50


class RoleError(Exception):
    """Rol değişikliği reddedildi; args[0] texts.py'deki bir anahtardır."""


def search(conn: Connection, query: str) -> list[dict]:
    """Ad, soyad, kurum adı veya e-postada (Türkçe'ye duyarlı) arar; boş sorguda en yeni kullanıcılar gelir."""
    where, params = "", []
    if query.strip():
        where = ("WHERE fold(first_name || ' ' || last_name || ' ' || coalesce(organization_name, '') || ' ' || email)"
                 " LIKE ? ESCAPE '\\'")
        params.append(like_pattern(fold(query.strip())))
    return db.many(conn, "SELECT id, first_name, last_name, organization_name, email, role, status FROM users "
                         f"{where} ORDER BY role = 'ADMIN' DESC, id DESC LIMIT ?", *params, SEARCH_LIMIT)


def get(conn: Connection, user_id: int) -> dict | None:
    """Tek kullanıcı (liste sütunlarıyla)."""
    return db.one(conn, "SELECT id, first_name, last_name, organization_name, email, role, status FROM users WHERE id = ?",
                  user_id)


def display(user: dict) -> str:
    """Panelde görünen ad: kurum adı veya ad soyad."""
    return user.get("organization_name") or f"{user['first_name']} {user['last_name']}"


def set_role(conn: Connection, user_id: int, grant: bool) -> tuple[str, dict]:
    """Rolü değiştirir; (ileti anahtarı, kullanıcı) döner. Son aktif yönetici düşürülemez. İşlem tek transaction'dır."""
    with db.transaction(conn):
        user = get(conn, user_id)
        if user is None:
            raise RoleError("user_missing")
        target = "ADMIN" if grant else "USER"
        if user["role"] == target:
            return "role_nochange", user
        if grant and user["status"] != "ACTIVE":
            raise RoleError("user_inactive")
        if not grant:
            others = db.scalar(conn, "SELECT count(*) FROM users WHERE role = 'ADMIN' AND status = 'ACTIVE' AND id != ?",
                               user_id)
            if not others:
                raise RoleError("last_admin")
        db.update(conn, "users", user_id, role=target)
        audit_repo.add(conn, None, "user.role_granted" if grant else "user.role_revoked",
                       {"actor": ACTOR, "target_id": user_id, "target_email": user["email"], "role": target}, PANEL_IP)
    return ("role_granted" if grant else "role_revoked"), user
