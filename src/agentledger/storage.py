import json
import sqlite3
import time
from contextlib import closing, contextmanager
from pathlib import Path

from .identity import canonical, digest


class Corrupt(ValueError):
    pass


class Divergence(ValueError):
    pass


class Store:
    def __init__(self, path, timeout=3):
        self.path = str(path)
        self.timeout = timeout
        with closing(self.connect()) as c:
            if c.execute("pragma journal_mode").fetchone()[0] != "delete":
                raise ValueError("requires DELETE journal on local disk")
            v = c.execute("pragma user_version").fetchone()[0]
            if v > 4:
                raise Corrupt("future database")
            for i in range(v + 1, 5):
                c.executescript(
                    "BEGIN IMMEDIATE;"
                    + Path(__file__).with_name(f"{i:03}.sql").read_text()
                    + "COMMIT;"
                )

    def connect(self):
        c = sqlite3.connect(self.path, timeout=self.timeout, isolation_level=None)
        c.row_factory = sqlite3.Row
        c.execute("pragma foreign_keys=on")
        c.execute("pragma synchronous=full")
        return c

    @contextmanager
    def tx(self, write=True):
        with closing(self.connect()) as c, c:
            c.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield c

    def backup(self, path):
        with Path(path).open("xb"):
            pass
        with closing(self.connect()) as c, closing(sqlite3.connect(path)) as dst:
            c.backup(dst)

    def validate(self, r):
        with self.tx(False) as c:
            if (
                c.execute("pragma integrity_check").fetchone()[0] != "ok"
                or c.execute("pragma foreign_key_check").fetchone()
            ):
                raise Corrupt("database integrity")
            return validate(c, r)


def row(c, r):
    a = c.execute("select * from runs where id=?", (r,)).fetchone()
    if a is None:
        raise KeyError(r)
    return a


def emit(c, r, kind, **data):
    c.execute("update runs set seq=seq+1 where id=?", (r,))
    a = row(c, r)
    payload = {
        "v": 1,
        "time": time.time(),
        "epoch": a["epoch"],
        "status": a["status"],
        "data": data,
    }
    checksum = digest([r, a["seq"], kind, payload])
    c.execute(
        "insert into events values(?,?,?,?,?)",
        (r, a["seq"], kind, canonical(payload), checksum),
    )


def results(c, r):
    return {
        s["name"]: json.loads(s["result"])
        for s in c.execute("select * from steps where run=?", (r,))
    }


def validate(c, r):
    a = row(c, r)
    plan = json.loads(a["plan"])
    if digest(plan) != a["fingerprint"]:
        raise Corrupt("plan")
    expected = {}
    operations: dict[str, list] = {}
    events = []
    for i, e in enumerate(
        c.execute("select * from events where run=? order by seq", (r,)), 1
    ):
        p = json.loads(e["payload"])
        if (
            e["seq"] != i
            or not isinstance(p, dict)
            or p.get("v") != 1
            or digest([r, i, e["kind"], p]) != e["checksum"]
        ):
            raise Corrupt(f"event {i}")
        d = p["data"]
        if i == 1 and (e["kind"] != "Created" or d["plan"] != a["fingerprint"]):
            raise Corrupt("creation")
        kind = e["kind"]
        if kind == "Intent":
            operations[d["op"]] = [d["name"], d["fp"], "prepared"]
        elif kind in ("Dispatch", "Lookup", "Outcome", "OperatorReceipt", "Decision"):
            op = d["op"]
            if op not in operations:
                raise Corrupt("missing intent")
            if kind in ("Dispatch", "Lookup"):
                operations[op][2] = "dispatched"
            elif kind == "Outcome":
                operations[op][2] = d["state"]
            elif kind == "OperatorReceipt" or d.get("action") == "accept":
                operations[op][2] = "confirmed"
            elif d.get("action") == "block" and d["reason"] != "no_proof":
                operations[op][2] = "blocked"
        elif kind == "Cancelled":
            for entry in operations.values():
                if entry[2] == "dispatched":
                    entry[2] = "unknown"
        if e["kind"] == "CompletedStep":
            if d["name"] in expected:
                raise Corrupt("double completion")
            expected[d["name"]] = [d["fingerprint"], d["result"]]
        events.append(dict(seq=i, kind=e["kind"], **p))
    persisted = {
        x["op"]: [x["name"], x["fp"], x["state"]]
        for x in c.execute("select * from effects where run=?", (r,))
    }
    if operations != persisted:
        raise Corrupt("effect projection")
    actual = {
        s["name"]: [s["fingerprint"], digest(json.loads(s["result"]))]
        for s in c.execute("select * from steps where run=?", (r,))
    }
    if (
        not events
        or a["seq"] != len(events)
        or events[-1]["status"] != a["status"]
        or expected != actual
    ):
        raise Corrupt("projection")
    return events
