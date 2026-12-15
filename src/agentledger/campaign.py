"""Run from the checkout. Each invocation creates a new immutable run directory."""

import datetime as dt
import hashlib
import json
import os
import platform
import random
import sqlite3
import statistics
import subprocess
import sys
import tempfile
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from importlib.metadata import version
from pathlib import Path

from .engine import Engine, Stale, demo
from .failurelab.process import revision, trial
from .failurelab.scenarios import Scenario
from .provider import Destination
from .workloads import long_run


def takeover():
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "run.db"
        e = Engine(path, lease=0.08)
        e.submit("run", demo())
        token = e.claim()
        time.sleep(0.11)
        final = Engine(path).run()
        rejected = False
        try:
            with e.db.tx() as c:
                e.finish(c, token[0], token[1], demo()["steps"][0], "stale", 99)
        except Stale:
            rejected = True
        return dict(
            old=token[1],
            new=final["epoch"],
            rejected=rejected,
            final=e.inspect("run")["results"]["one"],
        )


def batch(workers, jobs):
    from contextlib import contextmanager

    import psutil

    from .storage import Store

    class Measured(Store):
        @contextmanager
        def tx(self, write=True):
            with super().tx(write) as c:
                yield c
            counts.append(int(write))

    with tempfile.TemporaryDirectory() as folder:
        db = Path(folder) / "jobs.db"
        d = Destination(Path(folder) / "provider.db")
        import threading

        local = threading.local()
        durations: list[float] = []

        def timing(point, name):
            if point == "before_step":
                local.start = time.monotonic()
            if point == "after_commit":
                durations.append(time.monotonic() - local.start)

        e = Engine(db, provider=d, hook=timing)
        counts: list[int] = []
        e.db = Measured(db)
        for i in range(jobs):
            e.submit(str(i), long_run(10))
        counts.clear()
        proc = psutil.Process()
        cpu = time.process_time()
        start = time.monotonic()
        acquisitions: list[float] = []
        rss: list[int] = []

        def worker(_):
            while True:
                t = time.monotonic()
                token = e.claim()
                if token is None:
                    return
                acquisitions.append(time.monotonic() - t)
                e.execute(*token)
                rss.append(proc.memory_info().rss)

        with ThreadPoolExecutor(workers) as pool:
            list(pool.map(worker, range(workers)))
        elapsed = time.monotonic() - start
        used = time.process_time() - cpu
        events = [e.db.validate(str(i)) for i in range(jobs)]
        step_intervals = []
        for history in events:
            times = {}
            for x in history:
                if x["kind"] == "Attempt":
                    times[x["data"]["name"]] = x["time"]
                if x["kind"] == "CompletedStep":
                    step_intervals.append(x["time"] - times[x["data"]["name"]])
        with e.db.tx(False) as c:
            size = c.execute(
                "select sum(length(cast(payload as blob))) from events"
            ).fetchone()[0]
        return dict(
            workers=workers,
            jobs=jobs,
            completed=sum(h[-1]["kind"] == "Completed" for h in events),
            effects=len(d.evidence()["effects"]),
            calls=len(d.evidence()["calls"]),
            seconds=elapsed,
            transactions=len(counts) - 1,
            writes=sum(counts),
            cpu_seconds=used,
            sampled_max_rss=max(rss),
            database_bytes=db.stat().st_size,
            payload_bytes=size,
            acquisition_seconds=acquisitions,
            step_wall_intervals=step_intervals,
            step_seconds=durations,
        )


def run(root):
    import psutil

    design = json.loads(Path("benchmarks/design.json").read_text())
    commit = revision()
    run_id = uuid.uuid4().hex
    out = Path(root) / run_id
    dirty = bool(subprocess.check_output(["git", "status", "--porcelain"]))
    out.mkdir(parents=True, exist_ok=False)
    meta = dict(
        experiment_id=run_id,
        timestamp=dt.datetime.now(dt.UTC).isoformat(),
        git_commit=commit,
        dirty_working_tree_status=dirty,
        framework_versions={
            k: version(k)
            for k in (
                "agentledger",
                "langgraph",
                "langgraph-checkpoint-sqlite",
                "psutil",
            )
        },
        dependency_lock_hash=hashlib.sha256(Path("uv.lock").read_bytes()).hexdigest(),
        hardware=dict(
            cpu=platform.processor() or platform.machine(),
            logical=os.cpu_count(),
            ram=psutil.virtual_memory().total,
        ),
        operating_system=platform.platform(),
        python_version=sys.version,
        database_version=sqlite3.sqlite_version,
        database_settings="Ledger DELETE FULL FK, graph SqliteSaver defaults, provider sqlite3 defaults",
        workload="prepare then publish, separate takeover and ten-step batch",
        scenario=design,
        random_seed=design["seed"],
        concurrency=[1, *design["workers"]],
        retry_budget="one replacement, zero transport retries",
        durability_profile="see docs/methodology.md",
        execution_status="running",
        result_file_paths=["trials.jsonl", "batches.jsonl", "takeovers.jsonl"],
    )

    def save():
        (out / "manifest.json").write_text(json.dumps(meta, indent=2))

    save()
    print(out, flush=True)
    rng = random.Random(design["seed"])

    def record(name, block, fields):
        with (out / (name + ".jsonl")).open("a") as f:
            f.write(json.dumps(dict(block=block, **fields)) + "\n")

    try:
        for i in range(design["blocks"] + 1):
            arms = [x for x in design["arms"] if i or x[2] == "none"]
            rng.shuffle(arms)
            for framework, contract, barrier in arms:
                s = Scenario(
                    framework=framework,
                    contract=contract,
                    barrier=barrier,
                    seed=design["seed"] + i,
                    deadline=design["deadline"],
                )
                result = trial(s, commit)
                record("trials", i, result)
                print(i, framework, contract, barrier, result["result"], flush=True)
            if i:
                record("takeovers", i, takeover())
                for n in rng.sample(design["workers"], len(design["workers"])):
                    record("batches", i, batch(n, design["jobs"]))
        meta["execution_status"] = "finished"
    except BaseException:
        meta["execution_status"] = "interrupted"
        raise
    finally:
        save()


def rows(path, name):
    return [
        json.loads(line)
        for line in (Path(path) / (name + ".jsonl")).read_text().splitlines()
        if json.loads(line)["block"]
    ]


def report(path):
    from collections import Counter, defaultdict

    groups = defaultdict(list)
    for a in rows(path, "trials"):
        s = a["scenario"]
        groups[(s["framework"], s["contract"], s["barrier"])].append(a)
    print(
        "| Framework | Contract | Barrier | n | Fired | Outcomes | Requests | Effects | Models | Median ms (min to max) | Recovery ms |"
    )
    print("|---|---|---|---:|---:|---|---:|---:|---:|---:|---:|")
    for key, xs in sorted(groups.items()):

        def count(k, xs=xs):
            return sum(len(a.get("evidence", {}).get(k, [])) for a in xs)

        times = [a["elapsed"] * 1000 for a in xs if "elapsed" in a]
        rec = [a["recovery"] * 1000 for a in xs if "recovery" in a]
        models = sum(
            call["category"] == "model"
            for a in xs
            for call in a.get("evidence", {}).get("calls", [])
        )
        outcomes = ", ".join(
            f"{k} {v}" for k, v in sorted(Counter(a["result"] for a in xs).items())
        )
        print(
            "|",
            " | ".join(key),
            f"| {len(xs)} | {sum(a['fired'] for a in xs)} | {outcomes} | {count('requests')} | {count('effects')} | {models} |",
            f"{statistics.median(times):.1f} ({min(times):.1f} to {max(times):.1f})"
            if times
            else "-",
            "|",
            f"{statistics.median(rec):.1f}" if rec else "-",
            "|",
        )
    print(
        "\n| Workers | n | Completed | Median jobs/s | Median acquire ms | Median CPU s | Max sampled RSS MiB | Writes |\n|---:|---:|---:|---:|---:|---:|---:|---:|"
    )
    batches = rows(path, "batches")
    for n in sorted({a["workers"] for a in batches}):
        b = [a for a in batches if a["workers"] == n]
        print(
            f"| {n} | {len(b)} | {sum(a['completed'] for a in b)} | {statistics.median(a['completed'] / a['seconds'] for a in b):.2f} | {1000 * statistics.median(t for a in b for t in a['acquisition_seconds']):.2f} | {statistics.median(a['cpu_seconds'] for a in b):.3f} | {max(a['sampled_max_rss'] for a in b) / 2**20:.1f} | {sum(a['writes'] for a in b)} |"
        )
    take = rows(path, "takeovers")
    print(
        f"\nStale commits rejected with the winning result intact in {sum(a['rejected'] and a['final'] == 1 for a in take)} of {len(take)} takeovers."
    )


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser()
    p.add_argument("command", choices=["run", "report"])
    p.add_argument("path")
    a = p.parse_args()
    (run if a.command == "run" else report)(a.path)
