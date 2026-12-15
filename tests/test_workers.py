import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pytest

from agentledger.engine import Engine, Stale, demo, plan, step
from agentledger.provider import Destination
from agentledger.workers import backoff, renew, serve


def test_takeover(tmp_path):
    path = tmp_path / "e"
    a, b = Engine(path, lease=0.06), Engine(path)
    a.submit("r", demo())
    token = a.claim()
    assert token == ("r", 1)
    renew(a, *token)
    assert not b.claim()
    time.sleep(0.09)
    assert b.run()["epoch"] == 2
    with pytest.raises(Stale):
        with a.db.tx() as c:
            a.finish(c, *token, demo()["steps"][0], "fake", 99)
    assert a.inspect("r")["results"]["one"] == 1


def test_contention(tmp_path):
    path = tmp_path / "e"
    e = Engine(path)
    e.submit("r", demo())
    with ThreadPoolExecutor(8) as pool:
        assert (
            sum(
                x is not None for x in pool.map(lambda i: Engine(path).run(), range(12))
            )
            == 1
        )
    e.db.validate("r")


def test_renewal_and_shutdown(tmp_path):
    e = Engine(
        tmp_path / "e", lease=0.3, provider=Destination(tmp_path / "p", delay=0.6)
    )
    e.submit("r", plan(step("p", "publish")))
    stop = threading.Event()
    t = threading.Thread(target=serve, args=(e, stop, 2))
    t.start()
    try:
        end = time.monotonic() + 6
        while e.inspect("r")["status"] != "completed":
            assert time.monotonic() < end
            time.sleep(0.04)
    finally:
        stop.set()
        t.join(5)
    assert not t.is_alive()
    assert e.inspect("r")["epoch"] == 1
    assert any(x["kind"] == "Heartbeat" for x in e.db.validate("r"))


def test_exhaust(tmp_path):
    assert backoff(3, 2) == 8
    d = Destination(tmp_path / "p", fault="reject")
    e = Engine(tmp_path / "e", provider=d)
    e.submit("r", plan(step("p", "publish", attempts=2)))
    e.run()
    assert e.run()["status"] == "failed"
    assert len(d.evidence()["requests"]) == 2
