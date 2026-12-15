# 2. Authoritative state with transactional audit events

Accepted 2026-12-15. SQLite docs consulted on that date, excerpts from [isolation](https://sqlite.org/isolation.html), [atomic commit](https://sqlite.org/atomiccommit.html), [WAL](https://sqlite.org/wal.html), [transactions](https://sqlite.org/lang_transaction.html), [pragmas](https://sqlite.org/pragma.html), [backup](https://sqlite.org/backup.html) and [CPython sqlite3](https://docs.python.org/3/library/sqlite3.html).

Use rollback journal DELETE and synchronous FULL, foreign keys, short BEGIN IMMEDIATE transactions and finite busy waits. This sacrifices WAL read concurrency and avoids relying on fixes for the documented WAL-reset issue across bundled SQLite versions. State rows drive recovery. Events must agree on completed results and state. A hash detects accidental drift only. Use online backup, never copy a live file. No claims about drive flush honesty.
