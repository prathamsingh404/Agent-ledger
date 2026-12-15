import json
import sqlite3
import time
import uuid
from contextlib import closing

from ..effects import operation
from ..identity import digest
from ..tools import Mock, registry

REQUEST = {"output": "Collect sample totals"}


def publication(s, name="publish"):
    return dict(
        name=name,
        kind="publish",
        arg={"$": "facts"} if name == "publish" else "Archive complete",
        contract={"mode": "unknown" if s.contract == "blind" else s.contract},
    )


def publish(s, d, arg, hook, name="publish"):
    op = operation("trial", name)
    fp = digest([publication(s, name), arg])
    last = name == ("archive" if s.expected_effects == 2 else "publish")
    if last and s.control == "wrong_body":
        arg = "incorrect content"
    if last and s.control == "missing_write":
        return {"receipt": 999, "op": op, "fp": fp}
    value = d.send(
        op, fp, op if s.contract == "idempotent" else None, arg, uuid.uuid4().hex
    )
    hook("after_response", op)
    return value


def prepare(d):
    out = Mock(d).generate("trial/plan", REQUEST)
    tools = registry()
    d.count("trial/docs", "tool")
    docs = tools["retrieve", "1"].invoke(out)
    d.count("trial/facts", "tool")
    return tools["extract", "1"].invoke(docs)


def simple(path, s, d, hook):
    with closing(
        sqlite3.connect(
            ":memory:" if s.framework == "memory" else path / "steps.db",
            isolation_level=None,
        )
    ) as c:
        c.execute("create table if not exists steps(name text primary key,result text)")

        def once(n, fn):
            old = c.execute("select result from steps where name=?", (n,)).fetchone()
            if old:
                return json.loads(old[0])
            value = fn()
            c.execute("insert into steps values(?,?)", (n, json.dumps(value)))
            return value

        hook("ready", "trial")
        facts = once("plan", lambda: prepare(d))
        hook("after_plan", "facts")
        receipts = {"publish": once("publish", lambda: publish(s, d, facts, hook))}
        if s.expected_effects == 2:
            receipts["archive"] = once(
                "archive", lambda: publish(s, d, "Archive complete", hook, "archive")
            )
        return {"status": "completed", "results": receipts}


def ledger(path, s, d, hook):
    from ..engine import Engine, plan, step

    def observe(b, n):
        hook(b, n)
        if b == "after_commit" and n == "facts":
            hook("after_plan", n)

    e = Engine(path / "ledger.db", observe, 0.45, provider=d)
    p = plan(
        step("plan", "model", REQUEST),
        step("docs", "tool", {"$": "plan"}, tool="retrieve"),
        step("facts", "tool", {"$": "docs"}, tool="extract"),
        publication(s),
    )
    if s.expected_effects == 2:
        p["steps"].append(publication(s, "archive"))
    e.submit("trial", p)
    hook("ready", "trial")
    while e.inspect("trial")["status"] in ("running", "queued"):
        if not e.run("trial"):
            time.sleep(0.015)
    return dict(**e.inspect("trial"), events=e.db.validate("trial"))


def adapter(name):
    if name == "ledger":
        return ledger
    if name == "graph":
        from .graph import graph

        return graph
    if name == "dbos":
        from .dbos_adapter import dbos_app

        return dbos_app
    return simple
