"""Yalnız veritabanı, API olmadan: kurallar elle yazılmış SQL için bile geçerli olmalı.

Bu dosya, savunmanın son hattını (0007 trigger'ları, CHECK, UNIQUE ve kısmi indeksler) doğrudan SQL ile sınar.
Yani uygulamada bir hata olsa ya da biri veritabanına elle bağlansa bile bozuk veri girememelidir.
"""
from __future__ import annotations

import sqlite3

import pytest

from db import migrate as m

# Sabit uzak gelecek ve geçmiş zamanlar: ilanın süresi dolmuş mu sorusunu saate bağlı olmadan sınamak için.
FUTURE, PAST = "2999-01-01T00:00:00.000Z", "2000-01-01T00:00:00.000Z"


@pytest.fixture
def conn(tmp_path):
    """Üç kullanıcılı geçici bir veritabanı. Testler API'yi atlayıp doğrudan SQL ile kuralları dener."""
    path = tmp_path / "schema.db"
    m.migrate(path)
    conn = m.open_connection(path)
    for n in (1, 2, 3):
        conn.execute("INSERT INTO users (id, first_name, last_name, email, password_hash, kvkk_accepted_at)"
                     " VALUES (?, 'A', 'B', ?, 'x', ?)", (n, f"u{n}@example.com", PAST))
    yield conn
    conn.close()


def add_listing(conn, total=5, review="APPROVED", status="ACTIVE", expires=FUTURE, kind="OFFER") -> int:
    """Doğrudan SQL ile ilan ekler (API'nin denetimleri araya girmesin diye). Varsayılan: onaylı, yayında, süresi dolmamış."""
    return conn.execute(
        "INSERT INTO listings (owner_id, kind, category_id, title, total_quantity, remaining_quantity, city, district,"
        " latitude, longitude, review_status, status, expires_at)"
        " VALUES (1, ?, 1, 'Mont', ?, ?, 'Sivas', 'Merkez', 39, 37, ?, ?, ?)",
        (kind, total, total, review, status, expires)).lastrowid


def add_request(conn, listing, requester=2, quantity=1) -> int:
    """Doğrudan SQL ile talep ekler."""
    return conn.execute("INSERT INTO requests (listing_id, requester_id, quantity) VALUES (?, ?, ?)",
                        (listing, requester, quantity)).lastrowid


def set_status(conn, request, status):
    """Talebin durumunu doğrudan günceller. Geçerliliği trigger denetler."""
    conn.execute("UPDATE requests SET status = ? WHERE id = ?", (status, request))


def use_code(conn, request):
    """Talep için kullanılmış bir teslim kodu ekler (teslimin ön koşulu)."""
    conn.execute("INSERT INTO handovers (request_id, token, pin, used_at) VALUES (?, ?, '123456', ?)",
                 (request, f"{request:032d}", PAST))


def listing_state(conn, listing):
    """İlanın (kalan adet, durum) ikilisini döndürür."""
    return tuple(conn.execute("SELECT remaining_quantity, status FROM listings WHERE id = ?", (listing,)).fetchone())


def test_migrations_run_once_and_detect_edits(tmp_path, monkeypatch):
    """Göçler bir kez uygulanır, ikinci çalıştırma bir şey yapmaz. Uygulanmış göçün dosyası değişirse (sağlama toplamı) hata verir."""
    path = tmp_path / "a.db"
    assert len(m.migrate(path)) == 13
    assert m.migrate(path) == []
    conn = m.open_connection(path)
    conn.execute("UPDATE schema_migrations SET checksum = 'x' WHERE version = '0001_users'")
    conn.close()
    with pytest.raises(m.MigrationError, match="0001_users"):
        m.migrate(path)


def test_failed_migration_leaves_nothing_behind(tmp_path, monkeypatch):
    """Bir göç yarıda hata verirse hiçbir tablo kalmaz: her dosya tek işlemdir."""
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
    """Kullanıcı tablosundaki CHECK kısıtları: geçersiz e-posta, büyük harfli e-posta, yanlış telefon, bilinmeyen rol, kurum adsız kurumsal hesap, negatif puan ve STRICT tip hatası reddedilir."""
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(sql)


@pytest.mark.parametrize("total", [0, -3, 101])
def test_listing_quantity_bounds(conn, total):
    """İlan adedi 1 ile 100 arasında olmalı, sınır dışı değerler tabloya girmez."""
    with pytest.raises(sqlite3.IntegrityError):
        add_listing(conn, total=total)


@pytest.mark.parametrize("quantity", [0, -2, 6])
def test_request_quantity_must_fit(conn, quantity):
    """Talep adedi en az 1 olmalı ve ilandaki adedi aşmamalı (ör. 5 adetlik ilanda 6 istenemez)."""
    listing = add_listing(conn, total=5)
    with pytest.raises(sqlite3.IntegrityError):
        add_request(conn, listing, quantity=quantity)


@pytest.mark.parametrize("state", [
    {"review": "PENDING"}, {"review": "REJECTED"}, {"status": "CLOSED"}, {"status": "REMOVED"}, {"expires": PAST},
])
def test_request_needs_a_live_listing(conn, state):
    """Onaysız, reddedilmiş, kapalı, kaldırılmış veya süresi dolmuş ilana talep eklenemez (trigger)."""
    listing = add_listing(conn, **state)
    with pytest.raises(sqlite3.IntegrityError, match="listing_unavailable"):
        add_request(conn, listing)


def test_owner_cannot_request_own_listing(conn):
    """İlan sahibi kendi ilanına talep gönderemez (trigger)."""
    with pytest.raises(sqlite3.IntegrityError, match="own_listing"):
        add_request(conn, add_listing(conn), requester=1)


def test_one_open_request_per_person(conn):
    """Bir kişinin bir ilanda aynı anda tek açık talebi olur. Talep iptal edilince yenisi açılabilir (kısmi tekil indeks)."""
    listing = add_listing(conn)
    first = add_request(conn, listing)
    with pytest.raises(sqlite3.IntegrityError, match="UNIQUE"):
        add_request(conn, listing)
    set_status(conn, first, "CANCELLED")
    add_request(conn, listing)


def test_approval_reserves_and_cancel_releases_stock(conn):
    """Onay stoğu düşürür ve ilanı tükendi yapar, onaylı talebin iptali stoğu geri verir ve ilanı yeniden açar."""
    listing = add_listing(conn, total=3)
    request = add_request(conn, listing, quantity=3)
    assert listing_state(conn, listing) == (3, "ACTIVE")
    set_status(conn, request, "APPROVED")
    assert listing_state(conn, listing) == (0, "EXHAUSTED")
    set_status(conn, request, "CANCELLED")
    assert listing_state(conn, listing) == (3, "ACTIVE")


def test_two_approvals_cannot_oversell(conn):
    """Stoktan fazlası onaylanamaz: 3 adetlik ilanda 2 + 2 onaylanmaya çalışılırsa ikincisi reddedilir."""
    listing = add_listing(conn, total=3)
    a, b = add_request(conn, listing, 2, 2), add_request(conn, listing, 3, 2)
    set_status(conn, a, "APPROVED")
    with pytest.raises(sqlite3.IntegrityError, match="insufficient_stock"):
        set_status(conn, b, "APPROVED")


def test_released_stock_does_not_reopen_a_closed_listing(conn):
    """Kapatılmış ilanın stoğu geri gelse bile ilan yeniden açılmaz, yalnız EXHAUSTED (tükendi) durumundaki ilan açılır."""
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
    """Durum makinesi dışına çıkılamaz: ör. onaysız teslim, reddedilmiş talebi onaylama, geri dönüş."""
    request = add_request(conn, add_listing(conn))
    for status in path[:-1]:
        set_status(conn, request, status)
    with pytest.raises(sqlite3.IntegrityError, match="illegal_transition"):
        set_status(conn, request, path[-1])


def test_delivery_needs_a_used_code(conn):
    """Kullanılmış teslim kodu yoksa talep DELIVERED olamaz."""
    request = add_request(conn, add_listing(conn))
    set_status(conn, request, "APPROVED")
    with pytest.raises(sqlite3.IntegrityError, match="code_required"):
        set_status(conn, request, "DELIVERED")


def test_code_needs_an_approved_request(conn):
    """Teslim kodu yalnız onaylı talep için oluşturulabilir."""
    request = add_request(conn, add_listing(conn))
    with pytest.raises(sqlite3.IntegrityError, match="not_ready"):
        use_code(conn, request)


@pytest.mark.parametrize("kind, giver, receiver", [("OFFER", 1, 2), ("NEED", 2, 1)])
def test_delivery_updates_points_for_the_real_giver(conn, kind, giver, receiver):
    """Teslimde puan ve sayaçlar gerçek verene gider: bağış ilanında ilan sahibine, ihtiyaç ilanında talep edene."""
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
    """Puan katsayısı tablodaki veridir: değişince trigger kodu değişmeden yeni puan uygulanır."""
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
    """Talep ve ilan silinemez, talebin ilanı ve adedi değiştirilemez: geçmiş kayıt bozulmaz."""
    add_request(conn, add_listing(conn), quantity=2)
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(sql)


def test_audit_log_is_append_only(conn):
    """Denetim kaydı yalnız eklenir, güncellenemez ve silinemez."""
    conn.execute("INSERT INTO audit_logs (actor_id, action) VALUES (1, 'x')")
    for sql in ("UPDATE audit_logs SET action = 'y'", "DELETE FROM audit_logs"):
        with pytest.raises(sqlite3.IntegrityError, match="append_only"):
            conn.execute(sql)


def test_strangers_cannot_write_messages_or_ratings(conn):
    """Talebin tarafı olmayan kişi mesaj yazamaz, teslim edilmemiş talepte değerlendirme yapılamaz."""
    request = add_request(conn, add_listing(conn))
    with pytest.raises(sqlite3.IntegrityError, match="request.not_found"):
        conn.execute("INSERT INTO messages (request_id, sender_id, body) VALUES (?, 3, 'hi')", (request,))
    with pytest.raises(sqlite3.IntegrityError, match="not_completed"):
        conn.execute("INSERT INTO ratings (request_id, rater_id, ratee_id, score) VALUES (?, 2, 1, 5)", (request,))


def test_tags_are_shared_and_multivalued(conn):
    """Etiketler ilanlar arasında paylaşılır ve bir ilan aynı anahtarın birden çok değerini taşıyabilir. Aynı çift tekrar eklenemez, kullanımdaki etiket silinemez."""
    listing, other = add_listing(conn), add_listing(conn)
    red = conn.execute("INSERT INTO tags (key, value) VALUES ('renk', 'kırmızı')").lastrowid
    blue = conn.execute("INSERT INTO tags (key, value) VALUES ('renk', 'mavi')").lastrowid
    for target, tag in ((listing, red), (listing, blue), (other, red)):
        conn.execute("INSERT INTO listing_tags VALUES (?, ?)", (target, tag))
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO tags (key, value) VALUES ('renk', 'mavi')")
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("DELETE FROM tags WHERE id = ?", (red,))


NOW = "2026-01-01T00:00:00.000Z"


def verify(conn, user_id, channel, target):
    """Doğrudan SQL ile doğrulama satırı ekler."""
    conn.execute("INSERT INTO user_verifications VALUES (?, ?, ?, ?)", (user_id, channel, target, NOW))


def apply(conn, user_id, tc_hash):
    """Doğrudan SQL ile bekleyen kimlik başvurusu ekler."""
    return conn.execute("INSERT INTO identity_applications (user_id, full_name, tc_hash, tc_masked, birth_year, submitted_at)"
                        " VALUES (?, 'A B', ?, '1***1', 2000, ?)", (user_id, tc_hash, NOW)).lastrowid


def decide(conn, application_id, status, tc_hash):
    """Başvuruyu 3 numaralı kullanıcı adına sonuçlandırır."""
    conn.execute("UPDATE identity_applications SET status = ?, tc_hash = ?, reviewed_by = 3, reviewed_at = ? WHERE id = ?",
                 (status, tc_hash, NOW, application_id))


def test_changing_contact_drops_only_its_verification(conn):
    """E-posta değişince yalnız e-posta doğrulaması silinir, telefon ve öğrenci doğrulaması kalır. Eski adres başka hesapta yeniden kullanılabilir."""
    conn.execute("UPDATE users SET phone = '+905320000001' WHERE id = 1")
    verify(conn, 1, "email", "u1@example.com")
    verify(conn, 1, "phone", "+905320000001")
    verify(conn, 1, "edu", "a@cumhuriyet.edu.tr")
    conn.execute("UPDATE users SET email = 'new@example.com' WHERE id = 1")
    row = conn.execute("SELECT * FROM v_users WHERE id = 1").fetchone()
    assert row["email_verified_at"] is None and row["phone_verified_at"] == NOW and row["edu_email"] == "a@cumhuriyet.edu.tr"
    conn.execute("UPDATE users SET phone = NULL WHERE id = 1")
    assert conn.execute("SELECT phone_verified_at FROM v_users WHERE id = 1").fetchone()[0] is None
    conn.execute("UPDATE users SET email = 'u1@example.com' WHERE id = 2")
    verify(conn, 2, "email", "u1@example.com")


def test_verification_must_match_the_account_and_be_unique(conn):
    """Hesapta kayıtlı olmayan e-posta doğrulanamaz, aynı öğrenci e-postası iki hesapta olamaz, bilinmeyen kanal reddedilir."""
    verify(conn, 1, "edu", "a@cumhuriyet.edu.tr")
    for user_id, channel, target in ((1, "email", "u2@example.com"), (2, "phone", "+905320000002"),
                                     (2, "edu", "a@cumhuriyet.edu.tr"), (2, "fax", "x")):
        with pytest.raises(sqlite3.IntegrityError):
            verify(conn, user_id, channel, target)


def test_identity_history_is_kept_and_number_is_reusable_after_rejection(conn):
    """Reddedilen başvuru geçmişte kalır ve numarası serbesttir. Sonuçlanan başvuru değişmez, kişinin tek geçerli başvurusu olur."""
    first = apply(conn, 1, "h1")
    for user_id, tc_hash in ((2, "h1"), (1, "h2")):
        with pytest.raises(sqlite3.IntegrityError):
            apply(conn, user_id, tc_hash)
    with pytest.raises(sqlite3.IntegrityError):
        decide(conn, first, "REJECTED", "h1")  # ret anında özet silinmek zorunda
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("UPDATE identity_applications SET status = 'APPROVED' WHERE id = ?", (first,))  # karar veren yok
    decide(conn, first, "REJECTED", None)
    with pytest.raises(sqlite3.IntegrityError):
        decide(conn, first, "APPROVED", "h1")
    second = apply(conn, 1, "h1")
    assert conn.execute("SELECT identity_status FROM v_users WHERE id = 1").fetchone()[0] == "PENDING"
    decide(conn, second, "APPROVED", "h1")
    assert [r[0] for r in conn.execute("SELECT status FROM identity_applications ORDER BY id")] == ["REJECTED", "APPROVED"]
    rows = {r["id"]: r["identity_status"] for r in conn.execute("SELECT id, identity_status FROM v_users")}
    assert rows == {1: "APPROVED", 2: "NONE", 3: "NONE"}


def test_condition_flag_migration_keeps_existing_data(tmp_path, monkeypatch):
    """0009 canlı veritabanına uygulanır: eski kategori ve ilan satırları korunur, yemek durum kullanmaz, diğerleri kullanır."""
    old = tmp_path / "migrations_0001_0008"
    old.mkdir()
    for path in sorted(m.MIGRATIONS_DIR.glob("*.sql")):
        if path.stem < "0009":
            (old / path.name).write_bytes(path.read_bytes())
    live, latest = m.MIGRATIONS_DIR, tmp_path / "live.db"
    monkeypatch.setattr(m, "MIGRATIONS_DIR", old)
    assert len(m.migrate(latest)) == 8
    conn = m.open_connection(latest)
    conn.execute("INSERT INTO users (id, first_name, last_name, email, password_hash, kvkk_accepted_at)"
                 " VALUES (1, 'A', 'B', 'a@example.com', 'x', ?)", (PAST,))
    conn.execute("INSERT INTO listings (owner_id, kind, category_id, title, condition, remaining_quantity, city, district,"
                 " latitude, longitude, expires_at) VALUES (1, 'OFFER', (SELECT id FROM categories WHERE code = 'BOOK'),"
                 " 'Eski ilan', 'GOOD', 1, 'Ankara', 'Cankaya', 39.9, 32.8, ?)", (FUTURE,))
    conn.close()
    monkeypatch.setattr(m, "MIGRATIONS_DIR", live)
    assert m.migrate(latest) == ["0009_category_condition", "0010_user_avatar", "0011_unlimited_quantity", "0012_quota_limits", "0013_owner_role"]
    conn = m.open_connection(latest)
    assert conn.execute("SELECT title, condition FROM v_listings").fetchall()[0][:] == ("Eski ilan", "GOOD")
    flags = dict(conn.execute("SELECT code, uses_condition FROM categories").fetchall())
    assert flags["FOOD"] == 0 and flags["BOOK"] == 1 and flags["TEXTILE"] == 1
    conn.close()


def test_avatar_migration_keeps_existing_data_and_exposes_the_column(tmp_path, monkeypatch):
    """0010 canlı veritabanına uygulanır: eski kullanıcı ve ilan korunur, avatar_path NULL gelir, v_users ve v_listings yeni alanı açar."""
    old = tmp_path / "migrations_0001_0009"
    old.mkdir()
    for path in sorted(m.MIGRATIONS_DIR.glob("*.sql")):
        if path.stem < "0010":
            (old / path.name).write_bytes(path.read_bytes())
    live, latest = m.MIGRATIONS_DIR, tmp_path / "live.db"
    monkeypatch.setattr(m, "MIGRATIONS_DIR", old)
    assert len(m.migrate(latest)) == 9
    conn = m.open_connection(latest)
    conn.execute("INSERT INTO users (id, first_name, last_name, email, password_hash, kvkk_accepted_at)"
                 " VALUES (1, 'A', 'B', 'a@example.com', 'x', ?)", (PAST,))
    conn.execute("INSERT INTO listings (owner_id, kind, category_id, title, condition, remaining_quantity, city, district,"
                 " latitude, longitude, expires_at) VALUES (1, 'OFFER', (SELECT id FROM categories WHERE code = 'BOOK'),"
                 " 'Eski ilan', 'GOOD', 1, 'Ankara', 'Cankaya', 39.9, 32.8, ?)", (FUTURE,))
    conn.close()
    monkeypatch.setattr(m, "MIGRATIONS_DIR", live)
    assert m.migrate(latest) == ["0010_user_avatar", "0011_unlimited_quantity", "0012_quota_limits", "0013_owner_role"]
    conn = m.open_connection(latest)
    assert conn.execute("SELECT first_name, avatar_path FROM v_users").fetchall()[0][:] == ("A", None)
    row = conn.execute("SELECT title, condition, uses_condition, owner_avatar_path FROM v_listings").fetchall()[0]
    assert row[:] == ("Eski ilan", "GOOD", 1, None)
    conn.execute("UPDATE users SET avatar_path = 'avatars/1-x.png' WHERE id = 1")
    assert conn.execute("SELECT owner_avatar_path FROM v_listings").fetchone()[0] == "avatars/1-x.png"
    conn.close()


def test_unlimited_migration_keeps_existing_data_and_stops_stock_changes(tmp_path, monkeypatch):
    """0011 canlı veritabanına uygulanır: eski ilan sınırlı kalır, sınırsız ilanda onay ve iptal stoğu değiştirmez, ihtiyaç ilanı sınırsız olamaz."""
    old = tmp_path / "migrations_0001_0010"
    old.mkdir()
    for path in sorted(m.MIGRATIONS_DIR.glob("*.sql")):
        if path.stem < "0011":
            (old / path.name).write_bytes(path.read_bytes())
    live, latest = m.MIGRATIONS_DIR, tmp_path / "live.db"
    monkeypatch.setattr(m, "MIGRATIONS_DIR", old)
    assert len(m.migrate(latest)) == 10
    conn = m.open_connection(latest)
    for n in (1, 2):
        conn.execute("INSERT INTO users (id, first_name, last_name, email, password_hash, kvkk_accepted_at)"
                     " VALUES (?, 'A', 'B', ?, 'x', ?)", (n, f"u{n}@example.com", PAST))
    conn.execute("INSERT INTO listings (owner_id, kind, category_id, title, total_quantity, remaining_quantity, city,"
                 " district, latitude, longitude, expires_at, review_status) VALUES (1, 'OFFER',"
                 " (SELECT id FROM categories WHERE code = 'BOOK'), 'Eski ilan', 5, 5, 'Ankara', 'Cankaya', 39.9, 32.8, ?,"
                 " 'APPROVED')", (FUTURE,))
    conn.close()
    monkeypatch.setattr(m, "MIGRATIONS_DIR", live)
    assert m.migrate(latest) == ["0011_unlimited_quantity", "0012_quota_limits", "0013_owner_role"]
    conn = m.open_connection(latest)
    assert conn.execute("SELECT title, total_quantity, unlimited FROM v_listings").fetchall()[0][:] == ("Eski ilan", 5, 0)
    conn.execute("INSERT INTO listings (owner_id, kind, category_id, title, total_quantity, remaining_quantity, unlimited,"
                 " city, district, latitude, longitude, expires_at, review_status) VALUES (1, 'OFFER',"
                 " (SELECT id FROM categories WHERE code = 'BOOK'), 'Sinirsiz', 100, 100, 1, 'Ankara', 'Cankaya', 39.9,"
                 " 32.8, ?, 'APPROVED')", (FUTURE,))
    conn.execute("INSERT INTO requests (listing_id, requester_id, quantity) VALUES (2, 2, 40)")
    conn.execute("UPDATE requests SET status = 'APPROVED' WHERE id = 1")
    assert conn.execute("SELECT remaining_quantity, status FROM listings WHERE id = 2").fetchone()[:] == (100, "ACTIVE")
    conn.execute("UPDATE requests SET status = 'CANCELLED' WHERE id = 1")
    assert conn.execute("SELECT remaining_quantity FROM listings WHERE id = 2").fetchone()[0] == 100
    assert conn.execute("SELECT * FROM v_stock_drift").fetchall() == []
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO listings (owner_id, kind, category_id, title, total_quantity, remaining_quantity,"
                     " unlimited, city, district, latitude, longitude, expires_at) VALUES (1, 'NEED',"
                     " (SELECT id FROM categories WHERE code = 'BOOK'), 'Ihtiyac', 1, 1, 1, 'A', 'B', 39.9, 32.8, ?)",
                     (FUTURE,))
    conn.close()


def test_quota_limits_migration_keeps_usage_and_seeds_old_behaviour(tmp_path, monkeypatch):
    """0012 canlı veritabanına uygulanır: eski kota kullanımları korunur, bağış kullanımı yeni neden olarak eklenebilir, tohum eski davranıştır."""
    old = tmp_path / "migrations_0001_0011"
    old.mkdir()
    for path in sorted(m.MIGRATIONS_DIR.glob("*.sql")):
        if path.stem < "0012":
            (old / path.name).write_bytes(path.read_bytes())
    live, latest = m.MIGRATIONS_DIR, tmp_path / "live.db"
    monkeypatch.setattr(m, "MIGRATIONS_DIR", old)
    m.migrate(latest)
    conn = m.open_connection(latest)
    conn.execute("INSERT INTO users (id, first_name, last_name, email, password_hash, kvkk_accepted_at)"
                 " VALUES (1, 'A', 'B', 'a@example.com', 'x', ?)", (PAST,))
    conn.execute("INSERT INTO quota_uses (user_id, reason, ref_id) VALUES (1, 'NEED_LISTING', 7)")
    conn.close()
    monkeypatch.setattr(m, "MIGRATIONS_DIR", live)
    assert m.migrate(latest) == ["0012_quota_limits", "0013_owner_role"]
    conn = m.open_connection(latest)
    assert conn.execute("SELECT user_id, reason, ref_id FROM quota_uses").fetchall()[0][:] == (1, "NEED_LISTING", 7)
    conn.execute("INSERT INTO quota_uses (user_id, reason, ref_id) VALUES (1, 'OFFER_LISTING', 7)")
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO quota_uses (user_id, reason, ref_id) VALUES (1, 'OFFER_LISTING', 7)")
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO quota_uses (user_id, reason, ref_id) VALUES (1, 'OTHER', 8)")
    seed = {(r[0], r[1]): r[2] for r in conn.execute("SELECT account_type, action, weekly_limit FROM quota_limits")}
    assert seed == {("INDIVIDUAL", "REQUEST"): 3, ("ORGANIZATION", "REQUEST"): 3,
                    ("INDIVIDUAL", "DONATION"): None, ("ORGANIZATION", "DONATION"): None}
    assert conn.execute("SELECT bonus FROM quota_identity_bonus").fetchone()[0] == 3
    for bad in ("UPDATE quota_limits SET weekly_limit = -1", "UPDATE quota_limits SET weekly_limit = 1001",
                "UPDATE quota_identity_bonus SET bonus = -1", "INSERT INTO quota_identity_bonus (id, bonus) VALUES (2, 1)"):
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(bad)
    assert conn.execute("SELECT owner_role FROM v_listings").fetchall() == []
    conn.close()
