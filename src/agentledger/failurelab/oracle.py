"""Black-box provider checks plus white-box ledger history checks."""

from ..identity import digest


def violations(evidence, result, events, expected=1):
    bad = set()
    req = evidence["requests"]
    identities = {(r["op"], r["fp"], r["k"]) for r in req}
    if any((x["op"], x["fp"], x["k"]) not in identities for x in evidence["effects"]):
        bad.add("I5")
    if len(identities) > len({r["op"] for r in req}) or len(
        {r["attempt"] for r in req}
    ) != len(req):
        bad.add("I5")
    if len(evidence["effects"]) > expected or (
        result["status"] == "completed" and len(evidence["effects"]) != expected
    ):
        bad.add("I6")
    completed = {}
    epoch = 0
    terminal = False
    intent = None
    votes = {}
    approved: dict = {}
    fingerprints: dict = {}
    for i, event in enumerate(events, 1):
        kind = event["kind"]
        d = event["data"]
        name = d.get("name")
        if event["seq"] != i:
            bad.add("I1")
        if event["epoch"] < epoch:
            bad.add("I4")
        epoch = event["epoch"]
        if terminal and kind != "OperatorReceipt":
            bad.add("I12")
        if terminal == "Cancelled" and kind in ("Attempt", "Dispatch"):
            bad.add("I9")
        if kind in ("Completed", "Cancelled", "Failed"):
            terminal = kind
        if kind == "Attempt":
            if fingerprints.setdefault(name, d["fingerprint"]) != d["fingerprint"]:
                bad.add("I10")
            if name in votes and approved.get(name) != d["fingerprint"]:
                bad.add("I8")
        if kind == "ApprovalDecision" and d["decision"] == "granted":
            approved[name] = d["fp"]
        if kind == "Attempt" and name in completed:
            bad.add("I2")
        if kind == "CompletedStep":
            if name in completed:
                bad.add("I2")
            completed[name] = d["result"]
        if kind == "Intent":
            intent = (d["op"], d["fp"], d["key"])
        if kind == "Dispatch" and intent != (d["op"], d["fp"], d["key"]):
            bad.add("I5")
        if kind == "ApprovalRequested":
            votes[name] = (d["fp"], d["policy"])
        if kind == "ApprovalDecision" and votes.get(name) != (d["fp"], d["policy"]):
            bad.add("I8")
        if (
            kind == "Decision"
            and d["observed"] in ("unknown", "dispatched")
            and d["action"] == "send"
            and d["contract"]["mode"] != "idempotent"
        ):
            bad.add("I7")
    if events:
        actual = (
            result["result_digests"]
            if "result_digests" in result
            else {k: digest(v) for k, v in result["results"].items()}
        )
        if completed.keys() != actual.keys():
            bad.add("I11")
        if completed != actual:
            bad.add("I3")
        if events[-1]["status"] != result["status"]:
            bad.add("I12")
    return sorted(bad)
