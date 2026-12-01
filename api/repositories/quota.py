"""Haftalık başvuru kotası sorguları (quota_uses).

Katman: repository. Her başvuru bir satırdır; kota, pencere içindeki satır sayısıdır. Kullanan: api/services/quota.py.
"""
from __future__ import annotations

from sqlite3 import Connection

from api.core import database as db


def window(conn: Connection, user_id: int, since: str) -> db.Row:
    """`since` anından sonraki kullanım sayısı (used) ve en eski kullanım (oldest). En eskisi, hakkın ne zaman yenileneceğini verir."""
    return db.one(conn, "SELECT count(*) AS used, min(created_at) AS oldest FROM quota_uses"
                        " WHERE user_id = ? AND created_at > ?", user_id, since)


def add(conn: Connection, user_id: int, reason: str, ref_id: int) -> None:
    """Bir kota kullanımı kaydeder. (reason, ref_id) tekil olduğu için aynı başvuru iki kez sayılamaz."""
    db.insert(conn, "quota_uses", user_id=user_id, reason=reason, ref_id=ref_id)
