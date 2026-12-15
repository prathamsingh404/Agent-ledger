CREATE TABLE IF NOT EXISTS runs(
 id TEXT PRIMARY KEY NOT NULL, plan TEXT NOT NULL CHECK(json_valid(plan)), fingerprint TEXT NOT NULL,
 status TEXT NOT NULL, due REAL NOT NULL, owner TEXT, epoch INTEGER NOT NULL DEFAULT 0,
 expires REAL NOT NULL DEFAULT 0, seq INTEGER NOT NULL DEFAULT 0, created REAL NOT NULL);
CREATE INDEX IF NOT EXISTS ready ON runs(status,due,created);
CREATE TABLE IF NOT EXISTS events(
 run TEXT NOT NULL REFERENCES runs(id), seq INTEGER NOT NULL CHECK(seq>0), kind TEXT NOT NULL,
 payload TEXT NOT NULL CHECK(json_valid(payload)), checksum TEXT NOT NULL, PRIMARY KEY(run,seq));
CREATE TABLE IF NOT EXISTS steps(
 run TEXT NOT NULL REFERENCES runs(id), name TEXT NOT NULL, fingerprint TEXT NOT NULL,
 result TEXT NOT NULL CHECK(json_valid(result)), PRIMARY KEY(run,name));
PRAGMA user_version=1;
