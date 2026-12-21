CREATE TABLE IF NOT EXISTS bins (
    id INTEGER PRIMARY KEY,
    send_id TEXT NOT NULL UNIQUE,
    view_id TEXT NOT NULL UNIQUE,
    created_at INTEGER NOT NULL,
    expires_at INTEGER NOT NULL,
    response_status INTEGER NOT NULL,
    response_type TEXT NOT NULL,
    response_body TEXT NOT NULL,
    response_delay INTEGER NOT NULL
) STRICT;

CREATE INDEX IF NOT EXISTS bins_by_expiry ON bins (expires_at);

CREATE TABLE IF NOT EXISTS captures (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    bin_id INTEGER NOT NULL REFERENCES bins (id) ON DELETE CASCADE,
    received_at INTEGER NOT NULL,
    method TEXT NOT NULL,
    target TEXT NOT NULL,
    headers TEXT NOT NULL,
    body BLOB NOT NULL
) STRICT;

CREATE INDEX IF NOT EXISTS captures_by_bin ON captures (bin_id, id);
