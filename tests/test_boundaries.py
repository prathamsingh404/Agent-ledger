import multiprocessing as mp
import time
from uuid import uuid4

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from agentledger.controls import cancel, resolve_approval
from agentledger.engine import Engine, plan, step
from agentledger.provider import Destination
from agentledger.workloads import publish


def suspend(path, signal):
    Engine(path).run()
    signal.set()
    time.sleep(60)


@pytest.mark.parametrize("when", ["before", "eligible", "after"])
def test_timer_death(tmp_path, when):
    path = tmp_path / "db"
    e = Engine(path)
    e.submit(
        "r",
        plan(
            step("wait", "timer", 1.0 if when == "before" else 0.4), step("last", arg=7)
        ),
    )
    if when == "after":
        assert e.run()["status"] == "timer"
        time.sleep(0.45)
    signal = mp.Event()
    p = mp.Process(target=suspend, args=(path, signal))
    p.start()
    try:
        assert signal.wait(15)
        due = e.inspect("r")["due"]
        if when == "after":
            assert e.inspect("r")["status"] == "completed"
        if when == "eligible":
            time.sleep(max(0, due - time.time()) + 0.01)
        if when == "before":
            assert time.time() < due
    finally:
        p.kill()
        p.join(10)
    assert p.exitcode
    time.sleep(max(0, due - time.time()) + 0.01)
    Engine(path).run()
    assert e.inspect("r")["results"]["last"] == 7
    assert sum(v["kind"] == "TimerFired" for v in e.db.validate("r")) == 1


@settings(
    max_examples=20,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)
@given(
    st.lists(
        st.sampled_from(["grant", "deny", "cancel", "lost", "reject", "success"]),
        min_size=1,
        max_size=8,
    )
)
def test_approval_sequences(tmp_path, actions):
    path = tmp_path / uuid4().hex
    d = Destination(str(path) + ".pub")
    e = Engine(path, provider=d)
    e.submit("r", plan(publish("body", approval=20)))
    e.run()
    fp = e.db.validate("r")[-1]["data"]["fp"]
    decision = None
    stopped = False
    for action in actions:
        before = len(d.evidence()["requests"])
        if action == "cancel":
            cancel(e, "r")
            stopped = True
        elif action in ("grant", "deny"):
            if (decision and decision != action) or (stopped and not decision):
                with pytest.raises(ValueError):
                    resolve_approval(e, "r", "publish", fp, action == "grant", "actor")
            else:
                resolve_approval(e, "r", "publish", fp, action == "grant", "actor")
                decision = action
        else:
            d.fault = action
            e.run()
        if stopped or decision != "grant":
            assert len(d.evidence()["requests"]) == before
        assert len(d.evidence()["effects"]) <= 1
        e.db.validate("r")
