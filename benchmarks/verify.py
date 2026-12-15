"""Independent checks on stored evidence. Fails on incomplete campaign folders."""

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path


def verify(folder):
    if not __debug__:
        raise RuntimeError("verification requires assertions enabled")
    folder = Path(folder)
    meta = json.loads((folder / "manifest.json").read_text())
    assert (
        meta["execution_status"] == "finished" and not meta["dirty_working_tree_status"]
    )
    assert (
        meta["dependency_lock_hash"]
        == hashlib.sha256(
            (
                Path(__file__).with_name("pilot.lock")
                if meta["git_commit"] == "17bd2d01f3a5ac3ac036295887a03d4480430fed"
                else Path("uv.lock")
            ).read_bytes()
        ).hexdigest()
    )
    design = meta["scenario"]
    assert design == json.loads(Path("benchmarks/design.json").read_text())

    def read(k):
        return [
            json.loads(line)
            for line in (folder / (k + ".jsonl")).read_text().splitlines()
        ]

    totals = Counter()
    matched = set()
    coverage = Counter()
    for a in read("trials"):
        s = a["scenario"]
        assert a["git_commit"] == meta["git_commit"]
        k = (s["framework"], s["contract"], s["barrier"])
        coverage[(a["block"], k)] += 1
        if a.get("format") == 2:
            from agentledger.failurelab.audit import audit

            report = audit(a)
            if report["errors"] and not (
                k[2] == "random"
                and report["errors"] == ["fault did not fire"]
                and a["result"] == "INCONCLUSIVE"
            ):
                raise AssertionError(report)
        if not a["block"]:
            continue
        totals[a["result"]] += 1
        ev = a["evidence"]
        if k[2] == "random":
            assert a["result"] in ("INCONCLUSIVE", "PASS", "SAFETY_VIOLATION")
            assert (a["result"] == "INCONCLUSIVE") == (not a["fired"])
            assert len(ev["effects"]) == 1 + (a["result"] == "SAFETY_VIOLATION")
            continue
        if k[2] == "provider_commit":
            assert a["fired"] and a["exitcode"] != 0
            assert len(a["at_kill"]["effects"]) == 1
            assert (
                a["trace"][
                    next(
                        i
                        for i, x in enumerate(a["trace"])
                        if x["barrier"] == "provider_commit"
                    )
                ]["actor"]
                == 1
            )
        if k[1] == "idempotent":
            matched.update((x["op"], x["fp"], x["k"]) for x in ev["requests"])
        assert len(ev["effects"]) == 1 + (k[1] == "blind")
        assert a["result"] == {
            "blind": "SAFETY_VIOLATION",
            "unknown": "EXPECTED_SAFE_BLOCK",
        }.get(k[1], "PASS")
        assert len(ev["calls"]) == (6 if k[0] == "memory" and a["fired"] else 3)
    assert len(matched) == 1
    assert coverage == Counter(
        (i, tuple(arm))
        for i in range(design["blocks"] + 1)
        for arm in design["arms"]
        if i or arm[2] == "none"
    )
    batches = read("batches")
    assert len(batches) == design["blocks"] * len(design["workers"])
    assert all(
        a["completed"] == design["jobs"]
        and a["effects"] == 2 * a["jobs"]
        and len(a["step_seconds"]) == 10 * a["jobs"]
        for a in batches
    )
    take = read("takeovers")
    assert len(take) == design["blocks"] and all(
        a["old"] == 1 and a["new"] == 2 and a["rejected"] and a["final"] == 1
        for a in take
    )
    print(dict(totals))


if __name__ == "__main__":
    verify(sys.argv[1])
