import random
import sqlite3
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager

from .storage import emit


def backoff(attempt, base=0.1, jitter=0):
    if attempt < 1 or base < 0 or not 0 <= jitter <= 1:
        raise ValueError("retry settings")
    return min(60, base * 2 ** min(attempt - 1, 16)) * (1 - jitter * random.random())


def attempts(c, r, n):
    return c.execute(
        "select count(*) from events where run=? and kind='Attempt' and json_extract(payload,'$.data.name')=?",
        (r, n),
    ).fetchone()[0]


def retry(c, r, s, unknown=False):
    from .engine import move

    count = attempts(c, r, s["name"])
    if count >= s.get("attempts", 3):
        move(c, r, "blocked" if unknown else "failed", "Exhausted", name=s["name"])
        return
    due = time.time() + backoff(count, s.get("base", 0), s.get("jitter", 0))
    c.execute("update runs set due=? where id=?", (due, r))
    move(c, r, "queued", "Retry", due=due, name=s["name"])


def renew(e, r, epoch):
    e.hook("before_renew", r)
    with e.db.tx() as c:
        e.owned(c, r, epoch)
        c.execute("update runs set expires=? where id=?", (time.time() + e.lease, r))
        emit(c, r, "Heartbeat", owner=e.worker)


@contextmanager
def heartbeat(e, token):
    from .engine import Stale

    stop = threading.Event()

    def loop():
        while not stop.wait(e.lease / 3):
            try:
                renew(e, *token)
            except (Stale, sqlite3.OperationalError):
                return

    t = threading.Thread(target=loop, daemon=True)
    t.start()
    try:
        yield
    finally:
        stop.set()
        t.join()


def serve(e, stop, concurrency=1, interval=0.15):
    from .engine import Stale

    if not 1 <= concurrency <= 32 or not 0.01 <= interval <= 30:
        raise ValueError("worker bounds")

    def poll():
        while not stop.is_set():
            try:
                if not e.run():
                    stop.wait(interval)
            except Stale:
                continue
            except sqlite3.OperationalError as ex:
                if ex.sqlite_errorcode not in (
                    sqlite3.SQLITE_BUSY,
                    sqlite3.SQLITE_LOCKED,
                ):
                    stop.set()
                    raise
                stop.wait(interval)
            except BaseException:
                stop.set()
                raise

    with ThreadPoolExecutor(concurrency) as pool:
        tasks = [pool.submit(poll) for _ in range(concurrency)]
        for task in tasks:
            task.result()
