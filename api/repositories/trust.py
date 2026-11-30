"""Ratings, badges, reports."""
from __future__ import annotations

from sqlite3 import Connection

from api.core import database as db

RECENT_RATINGS = 10
REPORT_LIST_LIMIT = 300

_RATING = ("SELECT t.*, u.first_name, u.last_name, u.organization_name"
           " FROM ratings t JOIN users u ON u.id = t.rater_id")


def ratings_of_request(conn: Connection, request_id: int) -> dict[int, db.Row]:
    return {r["rater_id"]: r for r in db.many(conn, f"{_RATING} WHERE t.request_id = ?", request_id)}


def revealed_ratings(conn: Connection, user_id: int) -> list[db.Row]:
    """Only reviews whose counterpart exists: a one-sided review stays hidden on the public profile too."""
    return db.many(conn, f"{_RATING} WHERE t.ratee_id = ? AND EXISTS (SELECT 1 FROM ratings o"
                         " WHERE o.request_id = t.request_id AND o.rater_id = t.ratee_id)"
                         f" ORDER BY t.id DESC LIMIT {RECENT_RATINGS}", user_id)


def add_rating(conn: Connection, **values) -> None:
    db.insert(conn, "ratings", **values)


def badges(conn: Connection, user_id: int) -> list[db.Row]:
    return db.many(conn, "SELECT code, awarded_at FROM user_badges WHERE user_id = ? ORDER BY awarded_at, code", user_id)


def add_badge(conn: Connection, user_id: int, code: str) -> None:
    db.insert(conn, "user_badges", user_id=user_id, code=code)


def report(conn: Connection, report_id: int) -> db.Row | None:
    return db.one(conn, "SELECT * FROM reports WHERE id = ?", report_id)


def add_report(conn: Connection, **values) -> int:
    return db.insert(conn, "reports", **values)


def close_report(conn: Connection, report_id: int, **values) -> None:
    db.update(conn, "reports", report_id, **values)


def reports(conn: Connection, status: str | None, report_id: int | None, flag_threshold: int) -> list[db.Row]:
    """Subjects reported by many different people float to the top of the queue."""
    where = db.Where().add("r.status = ?", status).add("r.id = ?", report_id)
    return db.many(conn, f"""
        SELECT r.*, s.first_name || ' ' || s.last_name AS subject_name,
               p.first_name || ' ' || p.last_name AS reporter_name,
               coalesce(l.title, s.first_name || ' ' || s.last_name) AS target_label,
               (SELECT count(DISTINCT o.reporter_id) FROM reports o
                WHERE o.subject_user_id = r.subject_user_id AND o.status = 'OPEN') AS subject_open_reports
        FROM reports r
        JOIN users s ON s.id = r.subject_user_id
        JOIN users p ON p.id = r.reporter_id
        LEFT JOIN listings l ON l.id = r.target_id AND r.target_type = 'LISTING'
        {where.sql}
        ORDER BY (SELECT count(DISTINCT o.reporter_id) FROM reports o
                  WHERE o.subject_user_id = r.subject_user_id AND o.status = 'OPEN') >= ? DESC, r.id DESC
        LIMIT {REPORT_LIST_LIMIT}""", *where.params, flag_threshold)
