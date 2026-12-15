"""Synthetic destination. Its own commits are independent of the workflow."""

import sqlite3
import time
from contextlib import closing

from .effects import Rejected
from .identity import canonical


class Destination:
    def __init__(self, path, hook=lambda *a: None, *, fault="", visibility=0, delay=0):
        from pathlib import Path

        self.identity = "sqlite:" + str(Path(path).resolve())
        self.path = path
        self.hook = hook
        self.fault = fault
        self.visibility = visibility
        self.delay = delay
        with closing(sqlite3.connect(path)) as c:
            c.executescript("""
            create table if not exists requests(attempt text,op text,fp text,k text,t real);
            create table if not exists publications(id integer primary key,op text,fp text,k text,body text,visible real,expires real);
            create table if not exists calls(name text,category text,t real);
            """)

    def count(self, name, category):
        with closing(sqlite3.connect(self.path)) as c, c:
            c.execute("insert into calls values(?,?,?)", (name, category, time.time()))
            return c.execute(
                "select count(*) from calls where name=? and category=?",
                (name, category),
            ).fetchone()[0]

    def send(self, op, fp, key, arg, attempt, ttl=None, deadline=None):
        error = None
        with closing(sqlite3.connect(self.path)) as c, c:
            c.execute("begin immediate")
            t = time.time()
            c.execute(
                "insert into requests values(?,?,?,?,?)", (attempt, op, fp, key, t)
            )
            existing = c.execute(
                "select id,op,fp,body from publications where k=? and (expires is null or expires>?)",
                (key, t),
            ).fetchone()
            if deadline is not None and t >= deadline:
                error = "expired"
            elif self.fault == "reject":
                error = "rejected"
            elif existing:
                if existing[1:] != (op, fp, canonical(arg)):
                    error = "key conflict"
                else:
                    pid = existing[0]
            else:
                pid = c.execute(
                    "insert into publications(op,fp,k,body,visible,expires) values(?,?,?,?,?,?)",
                    (
                        op,
                        fp,
                        key,
                        canonical(arg),
                        t + self.visibility,
                        None if ttl is None else t + ttl,
                    ),
                ).lastrowid
        if error:
            raise Rejected(error)
        self.hook("provider_commit", op)
        if self.delay:
            time.sleep(self.delay)
        if self.fault == "lost":
            raise TimeoutError()
        if self.fault == "invalid":
            return {}
        return {"receipt": pid, "op": op, "fp": fp}

    def lookup(self, op, fp):
        with closing(sqlite3.connect(self.path)) as c:
            rows = c.execute(
                "select id,fp from publications where op=? and visible<=?",
                (op, time.time()),
            ).fetchall()
            if len(rows) == 1 and rows[0][1] == fp:
                return {"receipt": rows[0][0], "op": op, "fp": fp}
        return None

    def evidence(self):
        with closing(sqlite3.connect(self.path)) as c:
            c.row_factory = sqlite3.Row
            c.execute("begin")
            return {
                table: [dict(x) for x in c.execute(sql)]
                for table, sql in {
                    "requests": "select * from requests order by rowid",
                    "effects": "select id,op,fp,k from publications order by id",
                    "calls": "select * from calls order by rowid",
                }.items()
            }
