CREATE TABLE IF NOT EXISTS approvals(
 run TEXT NOT NULL REFERENCES runs(id), name TEXT NOT NULL, fp TEXT NOT NULL, policy TEXT NOT NULL, action TEXT NOT NULL,
 expires REAL NOT NULL, status TEXT NOT NULL CHECK(status IN ('pending','granted','denied','expired')),
 actor TEXT, decided REAL, PRIMARY KEY(run,name));
CREATE TABLE IF NOT EXISTS timers(run TEXT NOT NULL REFERENCES runs(id), name TEXT NOT NULL, deadline REAL NOT NULL, PRIMARY KEY(run,name));
PRAGMA user_version=3;
