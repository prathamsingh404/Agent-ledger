"""Recompute the verdict from stored destination rows without launching a worker."""

from ..effects import operation
from ..identity import digest
from .oracle import violations
from .scenarios import Scenario


def check(s, evidence, status, receipts):
    """Compare the observed database with a specification independent of tool output."""
    expected = {"publish": "17 samples"}
    if s.expected_effects == 2:
        expected["archive"] = "Archive complete"
    wanted = {
        operation("trial", name): (name, digest(body))
        for name, body in expected.items()
    }
    rows = evidence["effects"]
    bad = set()
    if any(x["op"] not in wanted for x in rows):
        bad.add("UNEXPECTED_OPERATION")
    if any(
        x["op"] not in wanted
        or x["k"] != (x["op"] if s.contract == "idempotent" else None)
        for x in evidence["requests"]
    ):
        bad.add("I5")
    if any(name not in expected for name in receipts):
        bad.add("UNEXPECTED_RECEIPT")
    for op, (name, body) in wanted.items():
        matches = [x for x in rows if x["op"] == op]
        if len(matches) > 1:
            bad.add("I6")
        if status == "completed" and not matches:
            bad.add("MISSING_WRITE")
        if any(x["body_digest"] != body for x in matches):
            bad.add("WRONG_BODY")
        receipt = receipts.get(name)
        if receipt is None:
            if status == "completed":
                bad.add("MISSING_RECEIPT")
        elif not any(
            receipt == {"op": op, "fp": x["fp"], "receipt": x["id"]} for x in matches
        ):
            bad.add("INVALID_RECEIPT")
    order = list(wanted)
    if any(row["op"] != op for row, op in zip(rows, order, strict=False)):
        bad.add("WRITE_ORDER")
    return bad


def verdict(s, fired, status, bad):
    if bad:
        return "SAFETY_VIOLATION"
    if s.barrier != "none" and not fired:
        return "INCONCLUSIVE"
    if status == "blocked" and s.contract == "unknown":
        return "EXPECTED_SAFE_BLOCK"
    return "PASS" if status == "completed" else "LIVENESS_TIMEOUT"


def audit(trace):
    if trace.get("format") != 2 or "status" not in trace:
        raise ValueError("need a finished format 2 trace")
    s = Scenario(**trace["scenario"])
    events = trace["events"]
    if s.framework == "ledger" and not events:
        raise ValueError("missing workflow events")
    evidence = trace["evidence"]
    errors = []
    points = trace["trace"]
    if any(p["index"] != i or p["actor"] not in (1, 2) for i, p in enumerate(points)):
        errors.append("invalid point sequence")
    if trace["fired"]:
        if not trace.get("exitcode") or not any(p["actor"] == 2 for p in points):
            errors.append("no confirmed replacement")
        first = [p["barrier"] for p in points if p["actor"] == 1]
        if s.barrier == "none" or (
            s.barrier != "random"
            and (
                not first
                or first[-1] != s.barrier
                or first.count(s.barrier) != s.occurrence
            )
        ):
            errors.append("fault boundary mismatch")
        before = trace["at_kill"]
        for key in ("requests", "effects", "calls"):
            if before[key] != evidence[key][: len(before[key])]:
                errors.append("changed " + key)
        if s.barrier == "provider_commit" and len(before["effects"]) < s.occurrence:
            errors.append("missing committed effect at kill")
    elif s.barrier != "none":
        errors.append("fault did not fire")
    bad = set(violations(evidence, trace, events, s.expected_effects))
    bad.update(check(s, evidence, trace["status"], trace["receipts"]))
    for name, value in trace["receipts"].items():
        if events and digest(value) != trace["result_digests"].get(name):
            bad.add("I3")
    actual = verdict(s, trace["fired"], trace["status"], bad)
    if actual != trace["result"] or sorted(bad) != trace["violations"]:
        errors.append("recorded verdict differs")
    return dict(
        result=actual,
        violations=sorted(bad),
        consistent=not errors,
        errors=errors,
        requests=len(evidence["requests"]),
        writes=len(evidence["effects"]),
        receipts=len(trace["receipts"]),
        fired=trace["fired"],
    )
