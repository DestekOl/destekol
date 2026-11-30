from __future__ import annotations

from sqlite3 import Connection

from api.core import database as db
from api.core.text import fold, like_pattern

_OPEN_SQL = "status IN ('ACTIVE', 'EXHAUSTED')"
ADMIN_LIST_LIMIT = 200


def get(conn: Connection, listing_id: int) -> db.Row | None:
    return db.one(conn, "SELECT * FROM v_listings WHERE id = ?", listing_id)


def create(conn: Connection, **values) -> int:
    return db.insert(conn, "listings", **values)


def update(conn: Connection, listing_id: int, **values) -> None:
    db.update(conn, "listings", listing_id, **values)


def open_ids(conn: Connection, owner_id: int) -> list[int]:
    return [r["id"] for r in db.many(conn, f"SELECT id FROM listings WHERE owner_id = ? AND {_OPEN_SQL}", owner_id)]


def due_ids(conn: Connection, now: str) -> list[int]:
    # EXHAUSTED listings wait for their deliveries; they expire only if stock comes back.
    rows = db.many(conn, "SELECT id FROM listings WHERE status = 'ACTIVE' AND expires_at <= ?", now)
    return [r["id"] for r in rows]


def for_owner(conn: Connection, owner_id: int, status: str | None) -> list[db.Row]:
    where = db.Where().add("owner_id = ?", owner_id).add("status = ?", status)
    return db.many(conn, f"SELECT * FROM v_listings {where.sql} ORDER BY id DESC", *where.params)


def feed(conn: Connection, now: str, *, kind: str | None, category: str | None, city: str | None, q: str | None,
         owner_id: int | None, tags: list[tuple[str, str]],
         box: tuple[float, float, float, float] | None) -> list[db.Row]:
    where = db.Where().add("review_status = ?", "APPROVED").add("status = ?", "ACTIVE").add("expires_at > ?", now)
    where.add("kind = ?", kind).add("category_code = ?", category).add("city = ?", city).add("owner_id = ?", owner_id)
    if q:
        like = like_pattern(fold(q.strip()))
        where.add("(fold(title) LIKE ? ESCAPE '\\' OR fold(description) LIKE ? ESCAPE '\\' OR EXISTS ("
                  "SELECT 1 FROM listing_tags lt JOIN tags t ON t.id = lt.tag_id"
                  " WHERE lt.listing_id = v_listings.id AND t.value LIKE ? ESCAPE '\\'))", like, like, like)
    for key, value in tags:
        where.add("EXISTS (SELECT 1 FROM listing_tags lt JOIN tags t ON t.id = lt.tag_id"
                  " WHERE lt.listing_id = v_listings.id AND t.key = ? AND t.value = ?)", key, value)
    if box:
        where.add("latitude BETWEEN ? AND ? AND longitude BETWEEN ? AND ?", *box)
    return db.many(conn, f"SELECT * FROM v_listings {where.sql} ORDER BY id DESC", *where.params)


def admin_search(conn: Connection, review_status: str | None, status: str | None, q: str | None) -> list[db.Row]:
    where = db.Where().add("review_status = ?", review_status).add("status = ?", status)
    if q:
        where.add("fold(title) LIKE ? ESCAPE '\\'", like_pattern(fold(q)))
    return db.many(conn, f"SELECT * FROM v_listings {where.sql} ORDER BY id DESC LIMIT {ADMIN_LIST_LIMIT}",
                   *where.params)
