import time
import uuid

from .effects import Contract, Rejected, decide, operation
from .identity import canonical
from .storage import Divergence, emit


def record(c, r, op, contract, state, action, reason, evidence=None):
    emit(
        c,
        r,
        "Decision",
        op=op,
        decision=uuid.uuid4().hex,
        contract=vars(contract),
        observed=state,
        action=action,
        reason=reason,
        evidence=evidence,
    )


def dispatch(e, r, epoch, s, arg, fp):
    from .engine import move

    n = s["name"]
    op = operation(r, n)
    contract = Contract(**s.get("contract", {}))
    key = op if contract.mode == "idempotent" else None
    if e.provider is None:
        raise ValueError("provider required")
    with e.db.tx() as c:
        e.owned(c, r, epoch)
        old = c.execute("select * from effects where op=?", (op,)).fetchone()
        if not old:
            c.execute(
                "insert into effects values(?,?,?,?,?,?,null)",
                (op, r, n, fp, "prepared", time.time()),
            )
            emit(c, r, "Intent", op=op, fp=fp, key=key, name=n)
            e.hook("before_intent_commit", op)
        elif old["fp"] != fp:
            raise Divergence(op)
    e.hook("after_intent", op)
    with e.db.tx() as c:
        e.owned(c, r, epoch)
        from .controls import allow

        if not allow(e, c, r, s, fp, arg):
            return False, None
        effect = c.execute("select * from effects where op=?", (op,)).fetchone()
        state = effect["state"]
        start = effect["started"]
        action, reason = decide(contract, state, time.time() - start)
        record(c, r, op, contract, state, action, reason)
        if action == "block":
            c.execute("update effects set state='blocked' where op=?", (op,))
            move(c, r, "blocked", "Unknown", op=op, reason=reason)
            return False, None
        attempt = uuid.uuid4().hex
        c.execute("update effects set state='dispatched' where op=?", (op,))
        emit(
            c,
            r,
            "Lookup" if action == "lookup" else "Dispatch",
            op=op,
            fp=fp,
            key=key,
            attempt=attempt,
        )
    e.hook("before_dispatch", op)
    failure = "unknown"
    error_type = "rejected"
    try:
        if action == "lookup":
            value = e.provider.lookup(op, fp)
        else:
            deadline = None if contract.ttl is None else start + contract.ttl
            value = e.provider.send(op, fp, key, arg, attempt, contract.ttl, deadline)
        if (
            not isinstance(value, dict)
            or value.get("op") != op
            or value.get("fp") != fp
            or not value.get("receipt")
        ):
            raise ValueError("unverified")
        canonical(value)
    except Rejected:
        if state in ("prepared", "rejected"):
            failure = "rejected"
    except Exception as ex:
        error_type = type(ex).__name__
    else:
        e.hook("after_response", op)
        with e.db.tx() as c:
            e.owned(c, r, epoch)
            c.execute(
                "update effects set state='confirmed',receipt=? where op=?",
                (canonical(value), op),
            )
            record(
                c,
                r,
                op,
                contract,
                state,
                "accept",
                "verified_receipt",
                value["receipt"],
            )
            e.finish(c, r, epoch, s, fp, value)
        return True, value
    with e.db.tx() as c:
        e.owned(c, r, epoch)
        c.execute("update effects set state=? where op=?", (failure, op))
        emit(c, r, "Outcome", op=op, state=failure, error=error_type)
        if action == "lookup" or (
            failure == "unknown" and contract.mode not in ("reconcile", "idempotent")
        ):
            record(c, r, op, contract, failure, "block", "no_proof")
            move(c, r, "blocked", "Unknown", op=op)
        else:
            from .workers import retry

            retry(c, r, s, failure == "unknown")
    return False, None
