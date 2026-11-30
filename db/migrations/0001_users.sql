-- Accounts, addresses, one-time codes.
-- Every timestamp is TEXT in UTC, fixed width (2026-11-30T17:36:53.123Z), so text order is time order.

CREATE TABLE users (
    id                    INTEGER PRIMARY KEY,
    account_type          TEXT NOT NULL DEFAULT 'INDIVIDUAL' CHECK (account_type IN ('INDIVIDUAL', 'ORGANIZATION')),
    organization_name     TEXT CHECK (organization_name IS NULL OR length(organization_name) BETWEEN 2 AND 120),
    first_name            TEXT NOT NULL CHECK (length(trim(first_name)) BETWEEN 1 AND 60),
    last_name             TEXT NOT NULL CHECK (length(trim(last_name)) BETWEEN 1 AND 60),
    email                 TEXT NOT NULL UNIQUE CHECK (email = lower(email) AND email LIKE '%_@_%._%'),
    phone                 TEXT UNIQUE CHECK (
        phone IS NULL OR (length(phone) = 13 AND phone LIKE '+905%' AND substr(phone, 2) NOT GLOB '*[^0-9]*')
    ),
    password_hash         TEXT NOT NULL,
    -- Bumped on password change / suspension: every token issued before that stops working.
    token_version         INTEGER NOT NULL DEFAULT 0,
    -- Giving and receiving are roles in a request, not in an account; only administration is a separate role.
    role                  TEXT NOT NULL DEFAULT 'USER' CHECK (role IN ('USER', 'ADMIN')),
    status                TEXT NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE', 'SUSPENDED', 'DELETED')),
    status_reason         TEXT,

    email_verified_at     TEXT,
    phone_verified_at     TEXT,
    edu_email             TEXT UNIQUE,
    edu_verified_at       TEXT,

    -- The T.C. number is never stored: the HMAC keeps it unique, the mask is for display.
    identity_status       TEXT NOT NULL DEFAULT 'NONE'
                          CHECK (identity_status IN ('NONE', 'PENDING', 'APPROVED', 'REJECTED')),
    identity_name         TEXT,
    tc_hash               TEXT UNIQUE,
    tc_masked             TEXT,
    birth_year            INTEGER CHECK (birth_year IS NULL OR birth_year BETWEEN 1900 AND 2100),
    identity_note         TEXT,
    identity_submitted_at TEXT,

    -- Counters are maintained only by triggers (0007); v_counter_drift proves they match the requests.
    given_count           INTEGER NOT NULL DEFAULT 0 CHECK (given_count >= 0),
    received_count        INTEGER NOT NULL DEFAULT 0 CHECK (received_count >= 0),
    points                INTEGER NOT NULL DEFAULT 0 CHECK (points >= 0),

    kvkk_accepted_at      TEXT NOT NULL,
    created_at            TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),

    CHECK ((account_type = 'ORGANIZATION') = (organization_name IS NOT NULL))
) STRICT;

CREATE INDEX ix_users_identity_status ON users (identity_status);

CREATE TABLE addresses (
    id           INTEGER PRIMARY KEY,
    user_id      INTEGER NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    title        TEXT NOT NULL CHECK (length(title) BETWEEN 2 AND 40),
    city         TEXT NOT NULL,
    district     TEXT NOT NULL,
    neighborhood TEXT,
    line         TEXT,
    latitude     REAL NOT NULL CHECK (latitude BETWEEN -90 AND 90),
    longitude    REAL NOT NULL CHECK (longitude BETWEEN -180 AND 180),
    is_default   INTEGER NOT NULL DEFAULT 0 CHECK (is_default IN (0, 1)),
    created_at   TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    UNIQUE (user_id, title)
) STRICT;

-- At most one default address per person.
CREATE UNIQUE INDEX uq_addresses_default ON addresses (user_id) WHERE is_default = 1;

CREATE TABLE verification_codes (
    id          INTEGER PRIMARY KEY,
    user_id     INTEGER NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    channel     TEXT NOT NULL CHECK (channel IN ('email', 'phone', 'edu', 'reset')),
    target      TEXT NOT NULL,
    code_hash   TEXT NOT NULL,
    attempts    INTEGER NOT NULL DEFAULT 0,
    expires_at  TEXT NOT NULL,
    consumed_at TEXT,
    created_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
) STRICT;

CREATE INDEX ix_verification_codes_lookup ON verification_codes (user_id, channel, created_at);
