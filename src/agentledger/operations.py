"""Local triage. Only sweep may change state, and only on a verified receipt."""

import sqlite3

from .controls import reconcile
from .storage import Corrupt, Divergence


def inbox(engine, limit=50, after="", effects_only=False):
    if type(limit) is not int or not 1 <= limit <= 500:
        raise ValueError("limit must be 1..500")
    with engine.db.tx(False) as c:
        rows = c.execute(
            """
        select runs.id, runs.status, effects.name, effects.op, effects.state, effects.fp,
               null as deadline, null as policy
        from runs join effects on runs.id=effects.run
        where runs.id>? and runs.status in ('blocked','cancelled')
          and effects.state in ('unknown','blocked','dispatched')
        union all
        select runs.id,runs.status,approvals.name,null,approvals.status,approvals.fp,
               approvals.expires,approvals.policy
        from runs join approvals on runs.id=approvals.run
        where runs.id>? and runs.status='approval' and approvals.status='pending' and ?=0
        order by 1,3 limit ?""",
            (after, after, int(effects_only), limit),
        ).fetchall()
        return [dict(x) for x in rows]


def sweep(engine, limit=50, after=""):
    items = []
    for item in inbox(engine, limit, after, True):
        try:
            matched = reconcile(engine, item["id"], item["name"])
            outcome = "confirmed" if matched else "unresolved"
        except (
            Divergence,
            Corrupt,
            ValueError,
            ConnectionError,
            TimeoutError,
            sqlite3.Error,
            OSError,
        ) as exc:
            outcome = type(exc).__name__
        items.append(dict(id=item["id"], step=item["name"], outcome=outcome))
    return {
        "checked": len(items),
        "remaining_in_batch": sum(x["outcome"] != "confirmed" for x in items),
        "items": items,
    }
