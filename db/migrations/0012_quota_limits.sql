-- 0012: Yönetici ayarlı haftalık limitler. Kota artık sabit ayar değil: hesap türü (Kişisel, Kurumsal) ile işlem
-- (Bağış, İsteme) çiftinin her biri için ayrı bir sayıdır. Sınırsız da seçilebilir.
--
-- İşlemler: DONATION = bağış (OFFER) ilanı açmak, REQUEST = isteme (ihtiyaç ilanı açmak ve bağış ilanına talep göndermek).
-- Önceden bağış ilanı hiç sınırlı değildi, bu yüzden DONATION tohum değeri NULL (sınırsız) olarak başlar: davranış değişmez.
-- REQUEST tohumu eski sabit ayarlardır (3, kimliği onaylıysa +3).

-- quota_limits: hesap türü ve işlem başına haftalık üst sınır. weekly_limit NULL "sınırsız" demektir, 0 ise "bu işlem kapalı".
CREATE TABLE quota_limits (
    account_type TEXT NOT NULL CHECK (account_type IN ('INDIVIDUAL', 'ORGANIZATION')),
    action       TEXT NOT NULL CHECK (action IN ('DONATION', 'REQUEST')),
    weekly_limit INTEGER CHECK (weekly_limit IS NULL OR weekly_limit BETWEEN 0 AND 1000),
    updated_at   TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    PRIMARY KEY (account_type, action)
) STRICT, WITHOUT ROWID;

INSERT INTO quota_limits (account_type, action, weekly_limit) VALUES
    ('INDIVIDUAL',   'DONATION', NULL),
    ('ORGANIZATION', 'DONATION', NULL),
    ('INDIVIDUAL',   'REQUEST',  3),
    ('ORGANIZATION', 'REQUEST',  3);

-- quota_identity_bonus: kimliği onaylı hesabın limitine eklenen sayı (tek satır, id her zaman 1). Sınırsız limite eklenmez.
CREATE TABLE quota_identity_bonus (
    id         INTEGER PRIMARY KEY CHECK (id = 1),
    bonus      INTEGER NOT NULL CHECK (bonus BETWEEN 0 AND 1000),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
) STRICT;

INSERT INTO quota_identity_bonus (id, bonus) VALUES (1, 3);

-- quota_uses.reason kontrolü yerinde değiştirilemez, tablo yeniden kurulur. Bağış ilanı için OFFER_LISTING eklendi.
-- Tabloya başka tablo bağlı değildir (yabancı anahtar yalnız users'a gider), satırlar aynen taşınır.
CREATE TABLE quota_uses_new (
    id         INTEGER PRIMARY KEY,
    user_id    INTEGER NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    -- Hakkın neye harcandığı: ihtiyaç ilanı (NEED_LISTING) ve talep (REQUEST) "isteme", bağış ilanı (OFFER_LISTING) "bağış" sayılır.
    reason     TEXT NOT NULL CHECK (reason IN ('NEED_LISTING', 'REQUEST', 'OFFER_LISTING')),
    ref_id     INTEGER NOT NULL,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    UNIQUE (reason, ref_id)
) STRICT;
INSERT INTO quota_uses_new (id, user_id, reason, ref_id, created_at)
    SELECT id, user_id, reason, ref_id, created_at FROM quota_uses;
DROP TABLE quota_uses;
ALTER TABLE quota_uses_new RENAME TO quota_uses;
CREATE INDEX ix_quota_uses_window ON quota_uses (user_id, created_at);
