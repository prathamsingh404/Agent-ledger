CREATE TABLE IF NOT EXISTS branches(run TEXT NOT NULL REFERENCES runs(id), name TEXT NOT NULL, child TEXT NOT NULL, result TEXT NOT NULL, PRIMARY KEY(run,name,child));
PRAGMA user_version=4;
