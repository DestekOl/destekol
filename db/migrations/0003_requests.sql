-- Requests, handover codes, safe points, meetings, messages.

CREATE TABLE requests (
    id            INTEGER PRIMARY KEY,
    listing_id    INTEGER NOT NULL REFERENCES listings (id) ON DELETE RESTRICT,
    requester_id  INTEGER NOT NULL REFERENCES users (id) ON DELETE RESTRICT,
    quantity      INTEGER NOT NULL DEFAULT 1 CHECK (quantity >= 1),
    note          TEXT NOT NULL DEFAULT '' CHECK (length(note) <= 500),
    status        TEXT NOT NULL DEFAULT 'PENDING'
                  CHECK (status IN ('PENDING', 'APPROVED', 'REJECTED', 'CANCELLED', 'DELIVERED')),
    -- Why it ended: OWNER, LISTING_CLOSED, NO_SHOW, ACCOUNT_CLOSED...
    status_reason TEXT,
    cancelled_by  INTEGER REFERENCES users (id),
    created_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    decided_at    TEXT,
    delivered_at  TEXT
) STRICT;

-- One open request per person per listing, even under concurrent clicks.
CREATE UNIQUE INDEX uq_requests_open ON requests (listing_id, requester_id)
    WHERE status IN ('PENDING', 'APPROVED');
CREATE INDEX ix_requests_listing ON requests (listing_id, status);
CREATE INDEX ix_requests_requester ON requests (requester_id, status);

-- Created when a request is approved. used_at is set by a correct QR/PIN; a request cannot become
-- DELIVERED without it (trigger in 0007).
CREATE TABLE handovers (
    request_id INTEGER PRIMARY KEY REFERENCES requests (id) ON DELETE CASCADE,
    token      TEXT NOT NULL UNIQUE CHECK (length(token) >= 32),
    pin        TEXT NOT NULL CHECK (length(pin) = 6 AND pin NOT GLOB '*[^0-9]*'),
    used_at    TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
) STRICT;

CREATE TABLE safe_points (
    id         INTEGER PRIMARY KEY,
    name       TEXT NOT NULL,
    type       TEXT NOT NULL CHECK (type IN ('POLICE', 'MUNICIPALITY', 'CAMPUS', 'MALL', 'PTT', 'OTHER')),
    city       TEXT NOT NULL,
    district   TEXT NOT NULL,
    address    TEXT NOT NULL,
    latitude   REAL NOT NULL CHECK (latitude BETWEEN -90 AND 90),
    longitude  REAL NOT NULL CHECK (longitude BETWEEN -180 AND 180),
    active     INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
) STRICT;

CREATE INDEX ix_safe_points_city ON safe_points (city, active);

CREATE TABLE meetings (
    id             INTEGER PRIMARY KEY,
    request_id     INTEGER NOT NULL UNIQUE REFERENCES requests (id) ON DELETE CASCADE,
    safe_point_id  INTEGER NOT NULL REFERENCES safe_points (id) ON DELETE RESTRICT,
    meeting_at     TEXT,
    status         TEXT NOT NULL DEFAULT 'SCHEDULED'
                   CHECK (status IN ('SCHEDULED', 'COMPLETED', 'CANCELLED', 'NO_SHOW')),
    absent_user_id INTEGER REFERENCES users (id),
    set_by         INTEGER NOT NULL REFERENCES users (id),
    created_at     TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at     TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    CHECK ((status = 'NO_SHOW') = (absent_user_id IS NOT NULL))
) STRICT;

CREATE TABLE messages (
    id         INTEGER PRIMARY KEY,
    request_id INTEGER NOT NULL REFERENCES requests (id) ON DELETE CASCADE,
    sender_id  INTEGER NOT NULL REFERENCES users (id) ON DELETE RESTRICT,
    body       TEXT NOT NULL CHECK (length(trim(body)) BETWEEN 1 AND 1000),
    read_at    TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
) STRICT;

CREATE INDEX ix_messages_request ON messages (request_id, id);
