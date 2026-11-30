"""Multivalued listing properties: tags(key, value) joined through listing_tags."""
from __future__ import annotations

from sqlite3 import Connection

from api.core import database as db

SUGGESTION_LIMIT = 30


def replace_for_listing(conn: Connection, listing_id: int, pairs: list[tuple[str, str]]) -> None:
    conn.execute("DELETE FROM listing_tags WHERE listing_id = ?", (listing_id,))
    for key, value in pairs:
        conn.execute("INSERT OR IGNORE INTO tags (key, value) VALUES (?, ?)", (key, value))
        conn.execute("INSERT OR IGNORE INTO listing_tags (listing_id, tag_id)"
                     " SELECT ?, id FROM tags WHERE key = ? AND value = ?", (listing_id, key, value))


def for_listings(conn: Connection, listing_ids: list[int]) -> dict[int, list[db.Row]]:
    """One query for a whole page instead of one per listing."""
    result: dict[int, list[db.Row]] = {listing_id: [] for listing_id in listing_ids}
    marks = ", ".join("?" * len(listing_ids))
    rows = db.many(conn, "SELECT lt.listing_id, t.key, t.value FROM listing_tags lt JOIN tags t ON t.id = lt.tag_id"
                         f" WHERE lt.listing_id IN ({marks}) ORDER BY t.key, t.value", *listing_ids)
    for row in rows:
        result[row["listing_id"]].append({"key": row["key"], "value": row["value"]})
    return result


def popular(conn: Connection, category: str | None, key: str | None) -> list[db.Row]:
    """Suggestions for the listing form, most used on published listings first."""
    where = db.Where().add("l.review_status = ?", "APPROVED")
    where.add("l.category_code = ?", category).add("t.key = ?", key)
    return db.many(conn, "SELECT t.key, t.value, count(*) AS uses FROM tags t"
                         " JOIN listing_tags lt ON lt.tag_id = t.id JOIN v_listings l ON l.id = lt.listing_id"
                         f" {where.sql} GROUP BY t.id ORDER BY uses DESC, t.key, t.value LIMIT {SUGGESTION_LIMIT}",
                   *where.params)
