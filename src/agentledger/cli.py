"""Trusted local operations. JSON by default, --compact for scripts."""

import argparse
import json
import platform
import shutil
import signal
import sqlite3
import sys
import threading
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from . import workloads
from .controls import cancel, reconcile, resolve_approval
from .engine import Engine, Stale, demo
from .failurelab.process import replay, trial
from .failurelab.scenarios import Scenario, capabilities
from .failurelab.simulator import minimize, simulate
from .provider import Destination
from .workers import serve

EXAMPLES = {
    "demo": demo,
    "report": workloads.report,
    "database": workloads.database,
    "coding": workloads.coding,
    "human": workloads.human,
    "parallel": workloads.parallel,
    "long": workloads.long_run,
}


def parser():
    p = argparse.ArgumentParser(prog="agentledger")
    p.add_argument("--db", default="ledger.db")
    p.add_argument("--compact", action="store_true")
    sub = p.add_subparsers(dest="command", required=True)
    for cmd in ("init", "doctor"):
        sub.add_parser(cmd)
    for action in ("inbox", "sweep"):
        q = sub.add_parser(action)
        q.add_argument("--limit", type=int, default=50)
        q.add_argument("--after", default="")
    w = sub.add_parser("worker")
    w.add_argument("--concurrency", type=int, default=1)
    for cmd in (
        "demo",
        "run",
        "status",
        "validate",
        "cancel",
        "effects",
        "approvals",
        "metrics",
        "submit",
        "vote",
        "reconcile",
    ):
        q = sub.add_parser(cmd)
        q.add_argument("id")
        if cmd == "submit":
            q.add_argument("example", choices=EXAMPLES)
        if cmd in ("vote", "reconcile"):
            q.add_argument("name")
        if cmd == "vote":
            q.add_argument("fingerprint")
            q.add_argument("decision", choices=["approve", "deny"])
            q.add_argument("--actor", required=True)
    sub.add_parser("backup").add_argument("path")
    f = sub.add_parser("fault")
    f.add_argument(
        "action",
        choices=[
            "run",
            "replay",
            "suite",
            "verify-suite",
            "audit",
            "simulate",
            "minimize",
            "capabilities",
        ],
    )
    f.add_argument("path", nargs="?")
    f.add_argument("--output")
    f.add_argument("--full", action="store_true")
    f.add_argument("--seed", type=int, default=42)
    f.add_argument(
        "--mode",
        choices=["blind", "idempotent", "reconcile", "unknown"],
        default="idempotent",
    )
    f.add_argument("--faults", default="loss")
    b = sub.add_parser("benchmark")
    b.add_argument("action", choices=["run", "report"])
    b.add_argument("path")
    return p


def doctor(e):
    def pkg(k):
        try:
            return version(k)
        except PackageNotFoundError:
            return None

    with e.db.tx(False) as c:
        settings = {
            k: c.execute("pragma " + k).fetchone()[0]
            for k in ("journal_mode", "synchronous", "foreign_keys", "user_version")
        }
    return dict(
        python=platform.python_version(),
        system=platform.system(),
        sqlite=sqlite3.sqlite_version,
        settings=settings,
        dependencies={
            k: pkg(k)
            for k in (
                "agentledger",
                "langgraph",
                "langgraph-checkpoint-sqlite",
                "dbos",
                "psutil",
            )
        },
        docker_cli=bool(shutil.which("docker")),
        ollama_cli=bool(shutil.which("ollama")),
        sigkill=hasattr(signal, "SIGKILL"),
    )


def fault(a):
    if a.action == "capabilities":
        return {
            k: capabilities(k)
            for k in ("memory", "checkpoint", "ledger", "graph", "dbos")
        }
    if a.action == "simulate":
        return simulate(a.seed, a.mode, a.faults.split(","))
    if a.action == "minimize":
        return {"faults": minimize(a.seed, a.mode, a.faults.split(","))}
    if not a.path:
        raise ValueError("supply path")
    if a.action in ("suite", "verify-suite"):
        from .failurelab.suite import run_suite, verify_suite

        return (
            run_suite(a.path, a.full) if a.action == "suite" else verify_suite(a.path)
        )
    if a.action == "audit":
        from .failurelab.audit import audit

        return audit(json.loads(Path(a.path).read_text(encoding="utf8")))
    data = (
        trial(Scenario(**json.loads(Path(a.path).read_text(encoding="utf8"))))
        if a.action == "run"
        else replay(a.path)
    )
    if a.output:
        with open(a.output, "x", encoding="utf8") as out:
            json.dump(data, out, indent=2)
    return data


def execute(a):
    cmd = a.command
    if cmd == "fault":
        return fault(a)
    if cmd == "benchmark":
        from .campaign import report, run

        return (run if a.action == "run" else report)(a.path)
    provider = (
        Destination(a.db + ".provider.db")
        if cmd in ("demo", "run", "worker", "reconcile", "sweep")
        else None
    )
    e = Engine(a.db, provider=provider)
    if cmd in ("init", "doctor"):
        return doctor(e)
    if cmd in ("inbox", "sweep"):
        from .operations import inbox, sweep

        return (inbox if cmd == "inbox" else sweep)(e, a.limit, a.after)
    if cmd == "backup":
        e.db.backup(a.path)
        return {"backup": a.path}
    if cmd == "worker":
        stop = threading.Event()
        for sig in (signal.SIGINT, signal.SIGTERM):
            signal.signal(sig, lambda *args: stop.set())
        serve(e, stop, a.concurrency)
        return {"stopped": True}
    r = a.id
    if cmd in ("demo", "submit"):
        e.submit(r, EXAMPLES["demo" if cmd == "demo" else a.example]())
    if cmd in ("demo", "run"):
        e.run(r)
    if cmd == "validate":
        return e.db.validate(r)
    if cmd == "cancel":
        cancel(e, r)
    if cmd == "vote":
        return {
            "vote": resolve_approval(
                e, r, a.name, a.fingerprint, a.decision == "approve", a.actor
            )
        }
    if cmd == "reconcile":
        return {"confirmed": reconcile(e, r, a.name)}
    if cmd == "metrics":
        from collections import Counter

        return Counter(x["kind"] for x in e.db.validate(r))
    if cmd in ("effects", "approvals"):
        with e.db.tx(False) as c:
            query = (
                "select * from effects where run=?"
                if cmd == "effects"
                else "select * from approvals where run=?"
            )
            return [dict(x) for x in c.execute(query, (r,))]
    return e.inspect(r)


def main():
    a = parser().parse_args()
    try:
        result = execute(a)
        if result is not None:
            print(json.dumps(result, indent=None if a.compact else 2))
        if isinstance(result, dict) and (
            "result" in result
            and result["result"] not in ("PASS", "EXPECTED_SAFE_BLOCK")
            or result.get("consistent") is False
            or result.get("same_class") is False
            or result.get("status") == "failed"
            or result.get("confirmed") is False
            or bool(result.get("remaining_in_batch"))
        ):
            return 1
    except (
        KeyError,
        ValueError,
        TypeError,
        OSError,
        sqlite3.Error,
        Stale,
        ImportError,
    ) as ex:
        print(f"{type(ex).__name__}: {ex}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
