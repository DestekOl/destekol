-- Categories, listings, tags, weekly quota.

CREATE TABLE categories (
    id          INTEGER PRIMARY KEY,
    code        TEXT NOT NULL UNIQUE CHECK (code = upper(code)),
    name        TEXT NOT NULL UNIQUE,
    description TEXT NOT NULL DEFAULT '',
    icon        TEXT NOT NULL DEFAULT 'box',
    -- Perishable categories get a short lifetime and need a hygiene confirmation.
    perishable  INTEGER NOT NULL DEFAULT 0 CHECK (perishable IN (0, 1)),
    active      INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    sort_order  INTEGER NOT NULL DEFAULT 100
) STRICT;

CREATE TABLE listings (
    id                 INTEGER PRIMARY KEY,
    owner_id           INTEGER NOT NULL REFERENCES users (id) ON DELETE RESTRICT,
    kind               TEXT NOT NULL CHECK (kind IN ('OFFER', 'NEED')),
    category_id        INTEGER NOT NULL REFERENCES categories (id) ON DELETE RESTRICT,
    title              TEXT NOT NULL CHECK (length(trim(title)) BETWEEN 3 AND 120),
    description        TEXT NOT NULL DEFAULT '',
    condition          TEXT CHECK (condition IN ('NEW', 'LIKE_NEW', 'GOOD', 'USED')),
    total_quantity     INTEGER NOT NULL DEFAULT 1 CHECK (total_quantity BETWEEN 1 AND 100),
    remaining_quantity INTEGER NOT NULL CHECK (remaining_quantity BETWEEN 0 AND total_quantity),
    hygiene_confirmed  INTEGER NOT NULL DEFAULT 0 CHECK (hygiene_confirmed IN (0, 1)),
    address_id         INTEGER REFERENCES addresses (id) ON DELETE SET NULL,
    -- Copied from the address: a later address edit must not move an existing listing.
    city               TEXT NOT NULL,
    district           TEXT NOT NULL,
    latitude           REAL NOT NULL CHECK (latitude BETWEEN -90 AND 90),
    longitude          REAL NOT NULL CHECK (longitude BETWEEN -180 AND 180),
    photo_path         TEXT,
    -- Two independent questions: "did an admin approve it?" and "where is it in its life?"
    review_status      TEXT NOT NULL DEFAULT 'PENDING' CHECK (review_status IN ('PENDING', 'APPROVED', 'REJECTED')),
    review_note        TEXT,
    reviewed_by        INTEGER REFERENCES users (id),
    reviewed_at        TEXT,
    status             TEXT NOT NULL DEFAULT 'ACTIVE'
                       CHECK (status IN ('ACTIVE', 'EXHAUSTED', 'COMPLETED', 'CLOSED', 'EXPIRED', 'REMOVED')),
    status_reason      TEXT,
    expires_at         TEXT NOT NULL,
    created_at         TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at         TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
) STRICT;

CREATE INDEX ix_listings_feed ON listings (review_status, status, kind, category_id);
CREATE INDEX ix_listings_owner ON listings (owner_id, status);
CREATE INDEX ix_listings_city ON listings (city);
CREATE INDEX ix_listings_location ON listings (latitude, longitude);
CREATE INDEX ix_listings_expiry ON listings (status, expires_at);

-- Multivalued attribute in first normal form. One tag is a key/value pair ("renk", "siyah"), shared by every
-- listing that uses it; a listing may carry several values of the same key.
CREATE TABLE tags (
    id    INTEGER PRIMARY KEY,
    key   TEXT NOT NULL CHECK (length(trim(key)) BETWEEN 1 AND 30),
    value TEXT NOT NULL CHECK (length(trim(value)) BETWEEN 1 AND 60),
    UNIQUE (key, value)
) STRICT;

CREATE TABLE listing_tags (
    listing_id INTEGER NOT NULL REFERENCES listings (id) ON DELETE CASCADE,
    tag_id     INTEGER NOT NULL REFERENCES tags (id) ON DELETE RESTRICT,
    PRIMARY KEY (listing_id, tag_id)
) STRICT, WITHOUT ROWID;

-- The primary key serves listing -> tags; this one serves tag -> listings.
CREATE INDEX ix_listing_tags_tag ON listing_tags (tag_id, listing_id);

CREATE TABLE quota_uses (
    id         INTEGER PRIMARY KEY,
    user_id    INTEGER NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    reason     TEXT NOT NULL CHECK (reason IN ('NEED_LISTING', 'REQUEST')),
    ref_id     INTEGER NOT NULL,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    UNIQUE (reason, ref_id)
) STRICT;

CREATE INDEX ix_quota_uses_window ON quota_uses (user_id, created_at);
