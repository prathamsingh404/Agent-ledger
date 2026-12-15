import time
from concurrent.futures import ThreadPoolExecutor

import pytest

from agentledger.controls import cancel, reconcile, resolve_approval
from agentledger.engine import Engine, Stale, plan, step
from agentledger.provider import Destination


def wait(tmp_path, seconds=10):
    e = Engine(tmp_path / "db", provider=Destination(tmp_path / "p"))
    e.submit("r", plan(step("post", "publish", "sample", approval=seconds)))
    assert e.run()["status"] == "approval"
    return e, e.db.validate("r")[-1]["data"]["fp"]


def test_vote(tmp_path):
    e, fp = wait(tmp_path)
    with pytest.raises(ValueError):
        resolve_approval(e, "r", "post", "wrong", True, "test")
    with ThreadPoolExecutor(4) as pool:
        assert set(
            pool.map(
                lambda i: resolve_approval(e, "r", "post", fp, True, "test"), range(5)
            )
        ) == {"granted"}
    with pytest.raises(ValueError):
        resolve_approval(e, "r", "post", fp, False, "test")
    assert Engine(tmp_path / "db", provider=e.provider).run()["status"] == "completed"
    assert cancel(e, "r") == "completed"


def test_expiry(tmp_path):
    e, fp = wait(tmp_path, 0.05)
    time.sleep(0.08)
    assert resolve_approval(e, "r", "post", fp, True, "test") == "expired"
    assert e.inspect("r")["status"] == "failed"


def test_policy(tmp_path):
    e, fp = wait(tmp_path)
    resolve_approval(e, "r", "post", fp, True, "test")
    assert (
        Engine(tmp_path / "db", policy="2", provider=e.provider).run()["status"]
        == "failed"
    )
    assert not e.provider.evidence()["requests"]


def test_offline_timer(tmp_path):
    e = Engine(tmp_path / "db")
    e.submit("r", plan(step("later", "timer", 0.05)))
    assert e.run()["status"] == "timer"
    time.sleep(0.08)
    assert Engine(tmp_path / "db").run()["status"] == "completed"


def test_cancel_race(tmp_path):
    e, fp = wait(tmp_path)
    resolve_approval(e, "r", "post", fp, True, "test")
    e.provider.hook = lambda *a: cancel(e, "r")
    with pytest.raises(Stale):
        e.run()
    assert reconcile(e, "r", "post")
    assert e.inspect("r")["status"] == "cancelled"
    assert not e.run()


def test_cancel_wait(tmp_path):
    e, fp = wait(tmp_path)
    with ThreadPoolExecutor(4) as pool:
        assert set(pool.map(lambda i: cancel(e, "r"), range(5))) == {"cancelled"}
    with pytest.raises(ValueError):
        resolve_approval(e, "r", "post", fp, True, "test")
