"""Haftalık başvuru kotası sorguları: kullanımlar (quota_uses) ve yönetici ayarlı limitler (quota_limits, quota_identity_bonus).

Katman: repository. Her başvuru bir satırdır; kota, pencere içindeki satır sayısıdır. İşlem (action) iki tanedir: DONATION
(bağış ilanı açmak) ve REQUEST (ihtiyaç ilanı açmak, bağış ilanına talep göndermek). Kullanan: api/services/quota.py.
"""
from __future__ import annotations

from sqlite3 import Connection

from api.core import database as db
from api.core.clock import now_text

# İşlem -> o işleme sayılan quota_uses.reason değerleri.
ACTION_REASONS: dict[str, tuple[str, ...]] = {
    "DONATION": ("OFFER_LISTING",),
    "REQUEST": ("NEED_LISTING", "REQUEST"),
}


def action_of(reason: str) -> str:
    """Bir kullanım nedeninin hangi işleme sayıldığı."""
    return next(action for action, reasons in ACTION_REASONS.items() if reason in reasons)


def window(conn: Connection, user_id: int, since: str, action: str) -> db.Row:
    """`since` anından sonraki, bu işleme ait kullanım sayısı (used) ve en eski kullanım (oldest). En eskisi, hakkın ne zaman yenileneceğini verir."""
    reasons = ACTION_REASONS[action]
    marks = ", ".join("?" * len(reasons))
    return db.one(conn, "SELECT count(*) AS used, min(created_at) AS oldest FROM quota_uses"
                        f" WHERE user_id = ? AND created_at > ? AND reason IN ({marks})", user_id, since, *reasons)


def add(conn: Connection, user_id: int, reason: str, ref_id: int) -> None:
    """Bir kota kullanımı kaydeder. (reason, ref_id) tekil olduğu için aynı başvuru iki kez sayılamaz."""
    db.insert(conn, "quota_uses", user_id=user_id, reason=reason, ref_id=ref_id)


def limits(conn: Connection) -> list[db.Row]:
    """Bütün limit hücreleri (hesap türü x işlem). weekly_limit None ise sınırsızdır."""
    return db.many(conn, "SELECT account_type, action, weekly_limit FROM quota_limits ORDER BY account_type, action")


def limit_of(conn: Connection, account_type: str, action: str) -> int | None:
    """Bir hücrenin haftalık limiti; None sınırsız demektir."""
    return db.scalar(conn, "SELECT weekly_limit FROM quota_limits WHERE account_type = ? AND action = ?",
                     account_type, action)


def set_limit(conn: Connection, account_type: str, action: str, weekly_limit: int | None) -> None:
    """Bir hücrenin limitini yazar (None = sınırsız)."""
    conn.execute("UPDATE quota_limits SET weekly_limit = ?, updated_at = ? WHERE account_type = ? AND action = ?",
                 (weekly_limit, now_text(), account_type, action))


def identity_bonus(conn: Connection) -> int:
    """Kimliği onaylı hesaba eklenen hak sayısı."""
    return db.scalar(conn, "SELECT bonus FROM quota_identity_bonus WHERE id = 1")


def set_identity_bonus(conn: Connection, bonus: int) -> None:
    """Kimlik bonusunu günceller."""
    conn.execute("UPDATE quota_identity_bonus SET bonus = ?, updated_at = ? WHERE id = 1", (bonus, now_text()))
