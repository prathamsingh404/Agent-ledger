"""Bounded parallel read-only research branches, ordered all-of join."""

import json
from concurrent.futures import ThreadPoolExecutor, as_completed

from .identity import canonical
from .storage import emit
from .tools import Mock
from .workers import retry


def gather(e, r, epoch, s, arg):
    n = s["name"]
    with e.db.tx(False) as c:
        done = {
            a["child"]: json.loads(a["result"])
            for a in c.execute("select * from branches where run=? and name=?", (r, n))
        }

    def call(k):
        with e.db.tx() as c:
            e.owned(c, r, epoch)
            emit(c, r, "BranchStarted", name=n, child=k)
        return Mock(e.provider).generate(r + "/" + n + "/" + k, arg[k])

    failed = False
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = {pool.submit(call, k): k for k in arg if k not in done}
        for future in as_completed(jobs):
            k = jobs[future]
            try:
                value = future.result()
            except (ConnectionError, ValueError, TimeoutError):
                failed = True
                continue
            with e.db.tx() as c:
                e.owned(c, r, epoch)
                c.execute(
                    "insert into branches values(?,?,?,?)", (r, n, k, canonical(value))
                )
                emit(c, r, "BranchDone", name=n, child=k)
            done[k] = value
    if failed:
        with e.db.tx() as c:
            e.owned(c, r, epoch)
            retry(c, r, s)
        return False, None
    return True, [done[k] for k in sorted(done)]
