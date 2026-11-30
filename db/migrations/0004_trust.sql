-- Ratings, badges, reports, point rules.

CREATE TABLE ratings (
    id         INTEGER PRIMARY KEY,
    request_id INTEGER NOT NULL REFERENCES requests (id) ON DELETE CASCADE,
    rater_id   INTEGER NOT NULL REFERENCES users (id) ON DELETE RESTRICT,
    ratee_id   INTEGER NOT NULL REFERENCES users (id) ON DELETE RESTRICT,
    score      INTEGER NOT NULL CHECK (score BETWEEN 1 AND 5),
    comment    TEXT NOT NULL DEFAULT '' CHECK (length(comment) <= 400),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    UNIQUE (request_id, rater_id),
    CHECK (rater_id <> ratee_id)
) STRICT;

CREATE INDEX ix_ratings_ratee ON ratings (ratee_id, created_at);

-- Badge rules live in api/config/catalog.py; this table only records who earned what.
CREATE TABLE user_badges (
    user_id    INTEGER NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    code       TEXT NOT NULL,
    awarded_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    PRIMARY KEY (user_id, code)
) STRICT, WITHOUT ROWID;

CREATE TABLE reports (
    id              INTEGER PRIMARY KEY,
    reporter_id     INTEGER NOT NULL REFERENCES users (id) ON DELETE RESTRICT,
    target_type     TEXT NOT NULL CHECK (target_type IN ('LISTING', 'USER')),
    target_id       INTEGER NOT NULL,
    subject_user_id INTEGER NOT NULL REFERENCES users (id) ON DELETE RESTRICT,
    reason          TEXT NOT NULL CHECK (reason IN ('FRAUD', 'INAPPROPRIATE', 'NO_SHOW', 'SPAM', 'OTHER')),
    details         TEXT NOT NULL DEFAULT '' CHECK (length(details) <= 1000),
    status          TEXT NOT NULL DEFAULT 'OPEN' CHECK (status IN ('OPEN', 'RESOLVED', 'DISMISSED')),
    resolution      TEXT,
    resolved_by     INTEGER REFERENCES users (id),
    created_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    resolved_at     TEXT,
    CHECK (reporter_id <> subject_user_id)
) STRICT;

CREATE UNIQUE INDEX uq_reports_open ON reports (reporter_id, target_type, target_id) WHERE status = 'OPEN';
CREATE INDEX ix_reports_subject ON reports (subject_user_id, status);

-- Read by the delivery trigger, so the reward can change without touching trigger code.
CREATE TABLE point_rules (
    code   TEXT PRIMARY KEY,
    points INTEGER NOT NULL CHECK (points >= 0)
) STRICT, WITHOUT ROWID;
