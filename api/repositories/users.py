from __future__ import annotations

from sqlite3 import Connection

from api.core import database as db
from api.core.text import fold, like_pattern

ADMIN_LIST_LIMIT = 100


def get(conn: Connection, user_id: int) -> db.Row | None:
    return db.one(conn, "SELECT * FROM users WHERE id = ?", user_id)


def by_email(conn: Connection, email: str) -> db.Row | None:
    return db.one(conn, "SELECT * FROM users WHERE email = ?", email)


def edu_email_taken(conn: Connection, email: str, except_user: int) -> bool:
    return db.scalar(conn, "SELECT 1 FROM users WHERE edu_email = ? AND id <> ?", email, except_user) is not None


def create(conn: Connection, **values) -> int:
    return db.insert(conn, "users", **values)


def update(conn: Connection, user_id: int, **values) -> None:
    db.update(conn, "users", user_id, **values)


def revoke_tokens(conn: Connection, user_id: int) -> None:
    conn.execute("UPDATE users SET token_version = token_version + 1 WHERE id = ?", (user_id,))


def search(conn: Connection, q: str | None, status: str | None, identity: str | None) -> list[db.Row]:
    where = db.Where().add("status = ?", status).add("identity_status = ?", identity)
    if q:
        like = like_pattern(fold(q))
        where.add("(fold(first_name || ' ' || last_name) LIKE ? ESCAPE '\\' OR email LIKE ? ESCAPE '\\'"
                  " OR phone LIKE ? ESCAPE '\\')", like, like, like)
    return db.many(conn, f"SELECT * FROM users {where.sql} ORDER BY id DESC LIMIT {ADMIN_LIST_LIMIT}", *where.params)


def rating_summary(conn: Connection, user_id: int) -> db.Row:
    row = db.one(conn, "SELECT average, count FROM v_user_ratings WHERE user_id = ?", user_id)
    return row or {"average": None, "count": 0}
