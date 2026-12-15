import json
import multiprocessing as mp
import random
import subprocess
import tempfile
import threading
import time
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from ..provider import Destination
from .adapters import adapter
from .oracle import violations
from .scenarios import Scenario, supported


def revision():
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=3,
        ).strip()
    except (OSError, subprocess.SubprocessError):
        return "unavailable"


def child(path, s, pipe):
    import os

    for flag in ("LANGCHAIN_TRACING", "LANGCHAIN_TRACING_V2", "LANGSMITH_TRACING"):
        os.environ[flag] = "false"
    seen = 0
    lock = threading.Lock()

    def hook(b, n):
        nonlocal seen
        with lock:
            seen += int(s.barrier == b)
            wait = b == s.barrier and seen == s.occurrence
            pipe.send(("point", b, n, time.time(), wait))
            if wait:
                pipe.recv()

    try:
        d = Destination(path / "oracle.db", hook)
        pipe.send(("result", adapter(s.framework)(path, s, d, hook)))
    except Exception as ex:
        pipe.send(("error", type(ex).__name__))
    finally:
        pipe.close()


def trial(s: Scenario, commit=None):
    start = time.monotonic()
    data = dict(
        scenario=vars(s),
        git_commit=commit or revision(),
        trace=[],
        fired=False,
        result="UNSUPPORTED_SCENARIO",
        violations=[],
    )
    if not supported(s):
        return data
    try:
        data["version"] = version(
            {"graph": "langgraph", "dbos": "dbos"}.get(s.framework, "agentledger")
        )
    except PackageNotFoundError:
        if s.framework in ("graph", "dbos"):
            return data
        data["version"] = "source"
    ctx = mp.get_context("spawn")
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder)
        d = Destination(path / "oracle.db")
        deadline = start + s.deadline
        killed = None
        answer = None
        for generation in (1, 2):
            spec = s if generation == 1 else Scenario(**{**vars(s), "barrier": "none"})
            parent, worker = ctx.Pipe()
            proc = ctx.Process(target=child, args=(path, spec, worker))
            proc.start()
            worker.close()
            random_at = None
            fire = False
            try:
                while True:
                    now = time.monotonic()
                    if now >= deadline:
                        data["result"] = "LIVENESS_TIMEOUT"
                        break
                    if random_at is not None and now >= random_at:
                        fire = proc.is_alive()
                        break
                    if not parent.poll(
                        min(
                            0.05,
                            deadline - now,
                            max(0, random_at - now) if random_at else 0.05,
                        )
                    ):
                        continue
                    msg = parent.recv()
                    if msg[0] == "result":
                        answer = msg[1]
                        break
                    if msg[0] == "error":
                        data.update(result="HARNESS_ERROR", error=msg[1])
                        break
                    _, b, n, wall, wait = msg
                    data["trace"].append(
                        dict(
                            index=len(data["trace"]),
                            elapsed=time.monotonic() - start,
                            actor=generation,
                            barrier=b,
                            subject=n,
                            wall=wall,
                        )
                    )
                    if b == "ready" and spec.barrier == "random":
                        random_at = time.monotonic() + random.Random(s.seed).uniform(
                            0, 0.05
                        )
                    if wait:
                        fire = True
                        break
            except (EOFError, OSError) as ex:
                data.update(result="HARNESS_ERROR", error=type(ex).__name__)
            finally:
                if not answer and proc.is_alive():
                    proc.kill()
                proc.join(5)
                if proc.is_alive():
                    proc.kill()
                    proc.join()
                parent.close()
            if not fire:
                break
            killed = time.monotonic()
            data.update(
                fired=bool(proc.exitcode), exitcode=proc.exitcode, at_kill=d.evidence()
            )
            if not data["fired"]:
                break
        data.update(evidence=d.evidence(), elapsed=time.monotonic() - start)
        if killed:
            data["recovery"] = time.monotonic() - killed
        if answer is not None:
            events = answer.pop("events", [])
            bad = violations(data["evidence"], answer, events)
            data.update(
                status=answer["status"],
                events=events,
                violations=bad,
                resumed=answer.get("resumed"),
            )
            data["result"] = (
                "INCONCLUSIVE"
                if s.barrier != "none" and not data["fired"]
                else "SAFETY_VIOLATION"
                if bad
                else "EXPECTED_SAFE_BLOCK"
                if answer["status"] == "blocked" and s.contract == "unknown"
                else "PASS"
                if answer["status"] == "completed"
                else "LIVENESS_TIMEOUT"
            )
        elif data["result"] == "UNSUPPORTED_SCENARIO":
            data["result"] = "INCONCLUSIVE"
    return data


def export(s, path):
    result = trial(s)
    with open(path, "x", encoding="utf8") as out:
        json.dump(result, out, indent=2)
    return result["result"]


def replay(path):
    prior = json.loads(Path(path).read_text(encoding="utf8"))
    run = trial(Scenario(**prior["scenario"]))
    return {
        **run,
        "same_class": (run["result"], run["violations"])
        == (prior["result"], prior["violations"]),
    }
