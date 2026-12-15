"""An executable, versioned set of recovery expectations for CI and local use."""

import datetime as dt
import hashlib
import json
import platform
import sqlite3
from pathlib import Path

from .audit import audit
from .process import revision, trial
from .scenarios import Scenario


def cases(full=False):
    # The expectations here are independent of runtime status and provider responses.
    yield Scenario(name="Keyed retry"), "PASS", 2, 1, None
    yield (
        Scenario(name="Receipt over HTTP", transport="http", contract="reconcile"),
        "PASS",
        1,
        1,
        None,
    )
    yield (
        Scenario(name="No safe retry", contract="unknown"),
        "EXPECTED_SAFE_BLOCK",
        1,
        1,
        None,
    )
    yield (
        Scenario(name="Second write", expected_effects=2, occurrence=2),
        "PASS",
        3,
        2,
        None,
    )
    yield (
        Scenario(name="Blind checkpoint", framework="checkpoint", contract="blind"),
        "SAFETY_VIOLATION",
        2,
        2,
        "I6",
    )
    yield (
        Scenario(
            name="Right count, wrong content",
            framework="checkpoint",
            expected_effects=2,
            control="wrong_body",
        ),
        "SAFETY_VIOLATION",
        3,
        2,
        "WRONG_BODY",
    )
    yield (
        Scenario(
            name="Receipt without a write",
            framework="checkpoint",
            expected_effects=2,
            control="missing_write",
        ),
        "SAFETY_VIOLATION",
        2,
        1,
        "MISSING_WRITE",
    )
    if full:
        for fw, label in [("graph", "LangGraph"), ("dbos", "DBOS")]:
            yield (
                Scenario(name=label + " with key", framework=fw, deadline=60),
                "PASS",
                2,
                1,
                None,
            )
            yield (
                Scenario(
                    name=label + " blind", framework=fw, contract="blind", deadline=60
                ),
                "SAFETY_VIOLATION",
                2,
                2,
                "I6",
            )


def assess(trace, case):
    scenario, outcome, requests, writes, issue = case
    if trace["scenario"] != vars(scenario):
        raise ValueError("different scenario in suite")
    if "status" not in trace:
        return False
    report = audit(trace)
    return bool(
        report["consistent"]
        and report["fired"]
        and report["result"] == outcome
        and report["requests"] == requests
        and report["writes"] == writes
        and (issue is None or issue in report["violations"])
        and (scenario.framework != "dbos" or trace.get("resumed") is True)
        and sum(x["category"] == "model" for x in trace["evidence"]["calls"]) == 1
    )


def run_suite(folder, full=False):
    root = Path(folder)
    root.mkdir(parents=True, exist_ok=False)
    commit = revision()
    files = []
    for i, case in enumerate(cases(full), 1):
        trace = trial(case[0], commit)
        path = root / f"case-{i:02d}.json"
        path.write_text(
            json.dumps(trace, indent=2) + "\n", encoding="utf8", newline="\n"
        )
        files.append(hashlib.sha256(path.read_bytes()).hexdigest())
    meta = {
        "schema": 1,
        "full": full,
        "git_commit": commit,
        "sha256": files,
        "finished": dt.datetime.now(dt.UTC).isoformat(),
        "python": platform.python_version(),
        "sqlite": sqlite3.sqlite_version,
        "platform": platform.platform(),
    }
    (root / "manifest.json").write_text(
        json.dumps(meta, indent=2) + "\n", encoding="utf8", newline="\n"
    )
    return verify_suite(root, render=True)


def verify_suite(folder, render=False):
    root = Path(folder)
    meta = json.loads((root / "manifest.json").read_text(encoding="utf8"))
    if meta["schema"] != 1 or type(meta["full"]) is not bool:
        raise ValueError("suite schema")
    profiles = list(cases(meta["full"]))
    if len(profiles) != len(meta["sha256"]):
        raise ValueError("suite coverage")
    summary = []
    traces = []
    for i, case in enumerate(profiles, 1):
        data = (root / f"case-{i:02d}.json").read_bytes()
        if hashlib.sha256(data).hexdigest() != meta["sha256"][i - 1]:
            raise ValueError(f"changed trace {i}")
        trace = json.loads(data)
        if trace["git_commit"] != meta["git_commit"]:
            raise ValueError("different code revision")
        ok = assess(trace, case)
        traces.append(trace)
        summary.append(
            dict(
                name=case[0].name, outcome=trace["result"], expected=case[1], matched=ok
            )
        )
    if render:
        from .viewer import write

        write(root, meta, traces, summary)
    return dict(
        result="PASS" if all(x["matched"] for x in summary) else "FAILED_EXPECTATIONS",
        matched=sum(x["matched"] for x in summary),
        cases=summary,
    )
