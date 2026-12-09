"""Yönetici rolü verme ve alma: tek kuralın tek yeri. Uygulama içi yönetici ekranı ve yerel bakım paneli (maintenance/) bunu kullanır.

Katman: servis. Kurallar: yalnız etkin hesap yönetici yapılır, son etkin yönetici düşürülemez, her değişiklik denetim kaydına
yazılır (user.role_granted / user.role_revoked). Kimin yaptığı çağıranın verdiği actor_id ile (uygulamada yönetici,
bakım panelinde boş) ve ayrıntıdaki ek alanlarla kaydedilir.
"""
from __future__ import annotations

from sqlite3 import Connection

from api.core import database as db
from api.core.context import Ctx
from api.core.errors import AppError
from api.repositories import audit as audit_repo
from api.repositories import users as repo


class RoleChangeError(Exception):
    """Rol değişikliği reddedildi; args[0]: user_missing, user_inactive veya last_admin."""


def change(conn: Connection, user_id: int, grant: bool, actor_id: int | None, ip: str | None,
           **detail) -> tuple[str, dict]:
    """Rolü değiştirir; (sonuç anahtarı, kullanıcı) döner: role_granted, role_revoked veya zaten öyleyse role_nochange.

    İşlem tek transaction'dır. Reddedilirse RoleChangeError fırlatır, hiçbir şey yazılmaz."""
    with db.transaction(conn):
        user = repo.get(conn, user_id)
        if user is None or user["status"] == "DELETED":
            raise RoleChangeError("user_missing")
        target = "ADMIN" if grant else "USER"
        if user["role"] == target:
            return "role_nochange", user
        if grant and user["status"] != "ACTIVE":
            raise RoleChangeError("user_inactive")
        if not grant and not repo.other_active_admins(conn, user_id):
            raise RoleChangeError("last_admin")
        repo.update(conn, user_id, role=target)
        audit_repo.add(conn, actor_id, "user.role_granted" if grant else "user.role_revoked",
                       {**detail, "target_id": user_id, "target_email": user["email"], "role": target}, ip)
    return ("role_granted" if grant else "role_revoked"), user


# Servis hatası anahtarı -> AppError anahtarı ve durum kodu.
_ERRORS = {"user_missing": ("user.not_found", 404), "user_inactive": ("user.role_inactive", 409),
           "last_admin": ("user.role_last_admin", 409)}


def set_role(ctx: Ctx, admin: dict, user_id: int, role: str) -> dict:
    """Yönetici başka birine ADMIN verir veya alır. Kendi yetkisini kaldıramaz (kendini dışarıda bırakmasın)."""
    if role == "USER" and user_id == admin["id"]:
        raise AppError("user.role_self_revoke", 409)
    try:
        change(ctx.conn, user_id, role == "ADMIN", admin["id"], ctx.ip)
    except RoleChangeError as exc:
        key, status = _ERRORS[exc.args[0]]
        raise AppError(key, status) from exc
    return repo.get(ctx.conn, user_id)
