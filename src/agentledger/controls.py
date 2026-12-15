import time

from .identity import canonical
from .storage import emit, row


def wake(c, r, t):
    from .engine import move

    for a in c.execute(
        """select id,status from runs where (? is null or id=?) and status in ('approval','timer') and due<=?""",
        (r, r, t),
    ).fetchall():
        if a["status"] == "timer":
            move(c, a["id"], "queued", "TimerFired")
        else:
            c.execute(
                "update approvals set status='expired' where run=? and status='pending'",
                (a["id"],),
            )
            move(c, a["id"], "failed", "ApprovalExpired")


def allow(e, c, r, s, fp, arg):
    from .engine import move

    n = s["name"]
    if s["kind"] == "timer":
        timer = c.execute(
            "select deadline from timers where run=? and name=?", (r, n)
        ).fetchone()
        if not timer:
            due = time.time() + float(arg)
            c.execute("insert into timers values(?,?,?)", (r, n, due))
            c.execute("update runs set due=? where id=?", (due, r))
            move(c, r, "timer", "TimerScheduled", name=n, due=due)
            return False
    if not s.get("approval"):
        return True
    grant = c.execute(
        "select * from approvals where run=? and name=?", (r, n)
    ).fetchone()
    if not grant:
        due = time.time() + s["approval"]
        c.execute(
            "insert into approvals values(?,?,?,?,?,?,'pending',null,null)",
            (r, n, fp, e.policy, canonical(arg), due),
        )
        c.execute("update runs set due=? where id=?", (due, r))
        move(c, r, "approval", "ApprovalRequested", name=n, fp=fp, policy=e.policy)
        return False
    valid = (
        grant["status"] == "granted"
        and grant["expires"] > time.time()
        and grant["policy"] == e.policy
        and grant["fp"] == fp
    )
    if not valid:
        uncertain = c.execute(
            "select 1 from effects where run=? and name=? and state in ('unknown','dispatched')",
            (r, n),
        ).fetchone()
        move(c, r, "blocked" if uncertain else "failed", "AuthorizationLost", name=n)
    return valid


def resolve_approval(e, r, name, fp, approve, actor):
    from .engine import move

    if type(approve) is not bool or not actor:
        raise ValueError("decision")
    status = "granted" if approve else "denied"
    with e.db.tx() as c:
        a = c.execute(
            "select * from approvals where run=? and name=?", (r, name)
        ).fetchone()
        if not a or a["fp"] != fp or e.policy != a["policy"]:
            raise ValueError("scope mismatch")
        if a["status"] == status:
            return status
        if row(c, r)["status"] != "approval" or a["status"] != "pending":
            raise ValueError("conflict")
        if a["expires"] <= time.time():
            wake(c, r, time.time())
            return "expired"
        c.execute(
            "update approvals set status=?,actor=?,decided=? where run=? and name=?",
            (status, actor, time.time(), r, name),
        )
        c.execute("update runs set due=0 where id=?", (r,))
        move(
            c,
            r,
            "queued" if approve else "failed",
            "ApprovalDecision",
            name=name,
            fp=fp,
            decision=status,
            policy=e.policy,
        )
        e.hook("before_approval_commit", name)
    e.hook("after_approval", name)
    return status


def cancel(e, r):
    from .engine import move

    with e.db.tx() as c:
        a = row(c, r)
        if a["status"] in ("completed", "failed", "cancelled"):
            return a["status"]
        c.execute(
            "update effects set state='unknown' where run=? and state='dispatched'",
            (r,),
        )
        move(c, r, "cancelled", "Cancelled")
        e.hook("before_cancel_commit", r)
        return "cancelled"


def reconcile(e, r, name):
    """Read-only destination lookup. Never authorizes a fresh send."""
    import json

    from .engine import move
    from .identity import digest
    from .storage import Divergence, validate
    from .validation import target

    with e.db.tx(False) as c:
        bindings = [v["data"]["target"] for v in validate(c, r) if v["kind"] == "Bound"]
        if bindings != [digest(target(e.provider))]:
            raise Divergence("destination changed")
        a = c.execute(
            "select * from effects where run=? and name=?", (r, name)
        ).fetchone()
        if (
            not a
            or a["state"] not in ("unknown", "blocked", "dispatched")
            or row(c, r)["status"] not in ("blocked", "cancelled")
        ):
            raise ValueError("no unresolved operation")
    receipt = e.provider.lookup(a["op"], a["fp"])
    if (
        not isinstance(receipt, dict)
        or receipt.get("op") != a["op"]
        or receipt.get("fp") != a["fp"]
        or not receipt.get("receipt")
    ):
        return False
    with e.db.tx() as c:
        validate(c, r)
        run = row(c, r)
        if run["status"] not in ("blocked", "cancelled"):
            raise ValueError("changed state")
        if (
            c.execute("select state from effects where op=?", (a["op"],)).fetchone()[0]
            == "confirmed"
        ):
            return True
        c.execute(
            "update effects set state='confirmed',receipt=? where op=?",
            (canonical(receipt), a["op"]),
        )
        emit(c, r, "OperatorReceipt", op=a["op"], receipt=receipt["receipt"])
        if run["status"] == "blocked":
            if not any(s["name"] == name for s in json.loads(run["plan"])["steps"]):
                raise ValueError("plan")
            c.execute(
                "insert into steps values(?,?,?,?)",
                (r, name, a["fp"], canonical(receipt)),
            )
            emit(
                c,
                r,
                "CompletedStep",
                name=name,
                fingerprint=a["fp"],
                result=digest(receipt),
            )
            move(c, r, "queued", "Reconciled")
    return True
