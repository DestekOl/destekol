"""Kullanıcı sorguları. Okuma v_users görünümünden (hesap + onay durumu), yazma users tablosuna yapılır.

Katman: repository. Kullanan: api/services/accounts.py, verification.py, identity.py ve routers/deps.py.
"""
from __future__ import annotations

from sqlite3 import Connection

from api.core import database as db
from api.core.text import fold, like_pattern

# Yönetici kullanıcı listesinin üst sınırı.
ADMIN_LIST_LIMIT = 100


def get(conn: Connection, user_id: int) -> db.Row | None:
    """Kullanıcıyı id ile getirir."""
    return db.one(conn, "SELECT * FROM v_users WHERE id = ?", user_id)


def by_email(conn: Connection, email: str) -> db.Row | None:
    """Kullanıcıyı e-postasıyla getirir. E-posta küçük harf saklandığı için çağıran küçültüp gönderir."""
    return db.one(conn, "SELECT * FROM v_users WHERE email = ?", email)


def create(conn: Connection, **values) -> int:
    """Kullanıcı ekler. E-posta ve telefon tekrarı veritabanındaki UNIQUE kısıtıyla yakalanır."""
    return db.insert(conn, "users", **values)


def update(conn: Connection, user_id: int, **values) -> None:
    """Kullanıcı alanlarını günceller."""
    db.update(conn, "users", user_id, **values)


def revoke_tokens(conn: Connection, user_id: int) -> None:
    """token_version'ı artırır: bu kişiye daha önce verilmiş bütün oturum anahtarları anında geçersiz olur."""
    conn.execute("UPDATE users SET token_version = token_version + 1 WHERE id = ?", (user_id,))


def search(conn: Connection, q: str | None, status: str | None, identity: str | None) -> list[db.Row]:
    """Yönetici araması: ad, e-posta veya telefona göre, isteğe bağlı hesap ve kimlik durumuyla süzülür."""
    where = db.Where().add("status = ?", status).add("identity_status = ?", identity)
    if q:
        like = like_pattern(fold(q))
        where.add("(fold(first_name || ' ' || last_name) LIKE ? ESCAPE '\\' OR email LIKE ? ESCAPE '\\'"
                  " OR phone LIKE ? ESCAPE '\\')", like, like, like)
    return db.many(conn, f"SELECT * FROM v_users {where.sql} ORDER BY id DESC LIMIT {ADMIN_LIST_LIMIT}", *where.params)


def rating_summary(conn: Connection, user_id: int) -> db.Row:
    """Kişinin puan ortalaması ve sayısı (v_user_ratings). Hiç puanı yoksa ortalama None, sayı 0."""
    row = db.one(conn, "SELECT average, count FROM v_user_ratings WHERE user_id = ?", user_id)
    return row or {"average": None, "count": 0}


def other_active_admins(conn: Connection, user_id: int) -> int:
    """Bu kullanıcı dışındaki etkin yönetici sayısı (son yöneticinin düşürülmesini engellemek için)."""
    return db.scalar(conn, "SELECT count(*) FROM users WHERE role = 'ADMIN' AND status = 'ACTIVE' AND id != ?", user_id)
