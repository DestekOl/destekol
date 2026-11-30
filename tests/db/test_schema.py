"""The database alone, without the API: rules must hold even for hand-written SQL."""
from __future__ import annotations

import sqlite3

import pytest

from db import migrate as m

FUTURE, PAST = "2999-01-01T00:00:00.000Z", "2000-01-01T00:00:00.000Z"


@pytest.fixture
def conn(tmp_path):
    path = tmp_path / "schema.db"
    m.migrate(path)
    conn = m.open_connection(path)
    for n in (1, 2, 3):
        conn.execute("INSERT INTO users (id, first_name, last_name, email, password_hash, kvkk_accepted_at)"
                     " VALUES (?, 'A', 'B', ?, 'x', ?)", (n, f"u{n}@example.com", PAST))
    yield conn
    conn.close()


def add_listing(conn, total=5, review="APPROVED", status="ACTIVE", expires=FUTURE, kind="OFFER") -> int:
    return conn.execute(
        "INSERT INTO listings (owner_id, kind, category_id, title, total_quantity, remaining_quantity, city, district,"
        " latitude, longitude, review_status, status, expires_at)"
        " VALUES (1, ?, 1, 'Mont', ?, ?, 'Sivas', 'Merkez', 39, 37, ?, ?, ?)",
        (kind, total, total, review, status, expires)).lastrowid


def add_request(conn, listing, requester=2, quantity=1) -> int:
    return conn.execute("INSERT INTO requests (listing_id, requester_id, quantity) VALUES (?, ?, ?)",
                        (listing, requester, quantity)).lastrowid


def set_status(conn, request, status):
    conn.execute("UPDATE requests SET status = ? WHERE id = ?", (status, request))


def use_code(conn, request):
    conn.execute("INSERT INTO handovers (request_id, token, pin, used_at) VALUES (?, ?, '123456', ?)",
                 (request, f"{request:032d}", PAST))


def listing_state(conn, listing):
    return tuple(conn.execute("SELECT remaining_quantity, status FROM listings WHERE id = ?", (listing,)).fetchone())


def test_migrations_run_once_and_detect_edits(tmp_path, monkeypatch):
    path = tmp_path / "a.db"
    assert len(m.migrate(path)) == 8
    assert m.migrate(path) == []
    conn = m.open_connection(path)
    conn.execute("UPDATE schema_migrations SET checksum = 'x' WHERE version = '0001_users'")
    conn.close()
    with pytest.raises(m.MigrationError, match="0001_users"):
        m.migrate(path)


def test_failed_migration_leaves_nothing_behind(tmp_path, monkeypatch):
    folder = tmp_path / "migrations"
    folder.mkdir()
    (folder / "0001_bad.sql").write_text("CREATE TABLE a (id INTEGER); CREATE TABLE a (id INTEGER);", encoding="utf-8")
    monkeypatch.setattr(m, "MIGRATIONS_DIR", folder)
    with pytest.raises(m.MigrationError):
        m.migrate(tmp_path / "b.db")
    conn = m.open_connection(tmp_path / "b.db")
    assert conn.execute("SELECT count(*) FROM sqlite_master WHERE name = 'a'").fetchone()[0] == 0
    conn.close()


@pytest.mark.parametrize("sql", [
    "UPDATE users SET email = 'notmail' WHERE id = 1",
    "UPDATE users SET email = 'Big@Example.com' WHERE id = 1",
    "UPDATE users SET phone = '05320000001' WHERE id = 1",
    "UPDATE users SET phone = '+905abc00000x' WHERE id = 1",
    "UPDATE users SET role = 'Bagisci' WHERE id = 1",
    "UPDATE users SET account_type = 'ORGANIZATION' WHERE id = 1",
    "UPDATE users SET points = -1 WHERE id = 1",
    "UPDATE users SET given_count = 'many' WHERE id = 1",
])
def test_user_constraints(conn, sql):
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(sql)


@pytest.mark.parametrize("total", [0, -3, 101])
def test_listing_quantity_bounds(conn, total):
    with pytest.raises(sqlite3.IntegrityError):
        add_listing(conn, total=total)


@pytest.mark.parametrize("quantity", [0, -2, 6])
def test_request_quantity_must_fit(conn, quantity):
    listing = add_listing(conn, total=5)
    with pytest.raises(sqlite3.IntegrityError):
        add_request(conn, listing, quantity=quantity)


@pytest.mark.parametrize("state", [
    {"review": "PENDING"}, {"review": "REJECTED"}, {"status": "CLOSED"}, {"status": "REMOVED"}, {"expires": PAST},
])
def test_request_needs_a_live_listing(conn, state):
    listing = add_listing(conn, **state)
    with pytest.raises(sqlite3.IntegrityError, match="listing_unavailable"):
        add_request(conn, listing)


def test_owner_cannot_request_own_listing(conn):
    with pytest.raises(sqlite3.IntegrityError, match="own_listing"):
        add_request(conn, add_listing(conn), requester=1)


def test_one_open_request_per_person(conn):
    listing = add_listing(conn)
    first = add_request(conn, listing)
    with pytest.raises(sqlite3.IntegrityError, match="UNIQUE"):
        add_request(conn, listing)
    set_status(conn, first, "CANCELLED")
    add_request(conn, listing)


def test_approval_reserves_and_cancel_releases_stock(conn):
    listing = add_listing(conn, total=3)
    request = add_request(conn, listing, quantity=3)
    assert listing_state(conn, listing) == (3, "ACTIVE")
    set_status(conn, request, "APPROVED")
    assert listing_state(conn, listing) == (0, "EXHAUSTED")
    set_status(conn, request, "CANCELLED")
    assert listing_state(conn, listing) == (3, "ACTIVE")


def test_two_approvals_cannot_oversell(conn):
    listing = add_listing(conn, total=3)
    a, b = add_request(conn, listing, 2, 2), add_request(conn, listing, 3, 2)
    set_status(conn, a, "APPROVED")
    with pytest.raises(sqlite3.IntegrityError, match="insufficient_stock"):
        set_status(conn, b, "APPROVED")


def test_released_stock_does_not_reopen_a_closed_listing(conn):
    listing = add_listing(conn, total=1)
    request = add_request(conn, listing)
    set_status(conn, request, "APPROVED")
    conn.execute("UPDATE listings SET status = 'CLOSED' WHERE id = ?", (listing,))
    set_status(conn, request, "CANCELLED")
    assert listing_state(conn, listing) == (1, "CLOSED")


@pytest.mark.parametrize("path", [
    ["DELIVERED"], ["REJECTED", "APPROVED"], ["CANCELLED", "PENDING"], ["APPROVED", "PENDING"], ["APPROVED", "REJECTED"],
])
def test_illegal_transitions(conn, path):
    request = add_request(conn, add_listing(conn))
    for status in path[:-1]:
        set_status(conn, request, status)
    with pytest.raises(sqlite3.IntegrityError, match="illegal_transition"):
        set_status(conn, request, path[-1])


def test_delivery_needs_a_used_code(conn):
    request = add_request(conn, add_listing(conn))
    set_status(conn, request, "APPROVED")
    with pytest.raises(sqlite3.IntegrityError, match="code_required"):
        set_status(conn, request, "DELIVERED")


def test_code_needs_an_approved_request(conn):
    request = add_request(conn, add_listing(conn))
    with pytest.raises(sqlite3.IntegrityError, match="not_ready"):
        use_code(conn, request)


@pytest.mark.parametrize("kind, giver, receiver", [("OFFER", 1, 2), ("NEED", 2, 1)])
def test_delivery_updates_points_for_the_real_giver(conn, kind, giver, receiver):
    listing = add_listing(conn, total=3, kind=kind)
    request = add_request(conn, listing, quantity=3)
    set_status(conn, request, "APPROVED")
    use_code(conn, request)
    set_status(conn, request, "DELIVERED")
    rows = {r["id"]: (r["given_count"], r["received_count"], r["points"]) for r in conn.execute("SELECT * FROM users")}
    assert rows[giver] == (3, 0, 30)
    assert rows[receiver] == (0, 3, 0)
    assert listing_state(conn, listing) == (0, "COMPLETED")
    assert conn.execute("SELECT * FROM v_counter_drift").fetchall() == []


def test_point_rule_is_data(conn):
    conn.execute("UPDATE point_rules SET points = 7")
    request = add_request(conn, add_listing(conn), quantity=2)
    set_status(conn, request, "APPROVED")
    use_code(conn, request)
    set_status(conn, request, "DELIVERED")
    assert conn.execute("SELECT points FROM users WHERE id = 1").fetchone()[0] == 14


@pytest.mark.parametrize("sql", [
    "DELETE FROM requests", "DELETE FROM listings", "DELETE FROM users WHERE id = 1",
    "UPDATE requests SET quantity = 1", "UPDATE requests SET listing_id = listing_id",
])
def test_history_cannot_be_rewritten(conn, sql):
    add_request(conn, add_listing(conn), quantity=2)
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(sql)


def test_audit_log_is_append_only(conn):
    conn.execute("INSERT INTO audit_logs (actor_id, action) VALUES (1, 'x')")
    for sql in ("UPDATE audit_logs SET action = 'y'", "DELETE FROM audit_logs"):
        with pytest.raises(sqlite3.IntegrityError, match="append_only"):
            conn.execute(sql)


def test_strangers_cannot_write_messages_or_ratings(conn):
    request = add_request(conn, add_listing(conn))
    with pytest.raises(sqlite3.IntegrityError, match="request.not_found"):
        conn.execute("INSERT INTO messages (request_id, sender_id, body) VALUES (?, 3, 'hi')", (request,))
    with pytest.raises(sqlite3.IntegrityError, match="not_completed"):
        conn.execute("INSERT INTO ratings (request_id, rater_id, ratee_id, score) VALUES (?, 2, 1, 5)", (request,))


def test_tags_are_shared_and_multivalued(conn):
    listing, other = add_listing(conn), add_listing(conn)
    red = conn.execute("INSERT INTO tags (key, value) VALUES ('renk', 'kırmızı')").lastrowid
    blue = conn.execute("INSERT INTO tags (key, value) VALUES ('renk', 'mavi')").lastrowid
    for target, tag in ((listing, red), (listing, blue), (other, red)):
        conn.execute("INSERT INTO listing_tags VALUES (?, ?)", (target, tag))
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO tags (key, value) VALUES ('renk', 'mavi')")
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("DELETE FROM tags WHERE id = ?", (red,))
