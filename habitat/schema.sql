PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS builds (
 id TEXT PRIMARY KEY, created_utc TEXT NOT NULL, seed INTEGER NOT NULL,
 preset TEXT NOT NULL, config_json TEXT NOT NULL, metrics_json TEXT NOT NULL,
 native_sha256 TEXT NOT NULL, output_dir TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS artifacts (
 build_id TEXT NOT NULL REFERENCES builds(id), name TEXT NOT NULL,
 sha256 TEXT NOT NULL, bytes INTEGER NOT NULL CHECK(bytes >= 0),
 PRIMARY KEY(build_id,name)
);
CREATE TABLE IF NOT EXISTS placements (
 build_id TEXT NOT NULL REFERENCES builds(id), ordinal INTEGER NOT NULL,
 x_m REAL NOT NULL, y_m REAL NOT NULL, z_m REAL NOT NULL,
 slope REAL NOT NULL CHECK(slope >= 0), PRIMARY KEY(build_id,ordinal)
);
CREATE INDEX IF NOT EXISTS builds_seed ON builds(seed,preset);
