import time

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from agentledger.controls import cancel
from agentledger.effects import Contract, decide
from agentledger.engine import Divergence, Engine, demo, plan, step
from agentledger.failurelab.simulator import simulate
from agentledger.provider import Destination
from models.explore import explore


def test_reference():
    assert not explore(True)["failures"] and not explore(False)["failures"]
    for k, arm in [
        (True, "fence"),
        (True, "dedup"),
        (False, "retry"),
        (True, "approval"),
    ]:
        assert explore(k, arm)["failures"]


@given(
    st.lists(
        st.sampled_from(["crash", "expire", "delay", "loss", "revoke"]), max_size=8
    ),
    st.integers(),
)
def test_schedules(faults, seed):
    assert simulate(seed, "idempotent", faults, 10)["effects"] == 1
    assert decide(Contract(), "unknown", 0)[0] == "block"


@settings(
    max_examples=25,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)
@given(
    st.lists(
        st.sampled_from(["run", "cancel", "submit", "claim", "expire"]),
        min_size=1,
        max_size=10,
    )
)
def test_actions(tmp_path, actions):
    import uuid

    e = Engine(tmp_path / uuid.uuid4().hex)
    e.submit("a", demo())
    terminal = None
    for action in actions:
        if action == "run":
            e.run()
        if action == "claim":
            e.claim()
        if action == "cancel":
            cancel(e, "a")
        if action == "submit":
            e.submit("a", demo())
        if action == "expire":
            with e.db.tx() as c:
                c.execute("update runs set expires=0")
        e.db.validate("a")
        status = e.inspect("a")["status"]
        if terminal:
            assert status == terminal
        if status in ("cancelled", "completed"):
            terminal = status


@pytest.mark.parametrize(
    "change", ["add", "remove", "rename", "version", "args", "reorder"]
)
def test_drift(tmp_path, change):
    e = Engine(tmp_path / "db")
    p = demo()
    e.submit("r", p)
    s = p["steps"]
    if change == "add":
        s.append(step("extra"))
    if change == "remove":
        s.pop()
    if change == "rename":
        s[0]["name"] = "new"
    if change == "version":
        p["version"] = "2"
    if change == "args":
        s[0]["arg"] = False
    if change == "reorder":
        s.reverse()
    with pytest.raises(Divergence):
        e.submit("r", p)


@pytest.mark.parametrize("mode", ["idempotent", "reconcile"])
def test_horizon(tmp_path, mode):
    d = Destination(tmp_path / "p", visibility=10, fault="lost")
    e = Engine(tmp_path / "e", provider=d)
    contract = dict(mode=mode, ttl=0.25 if mode == "idempotent" else None)
    e.submit("r", plan(step("post", "publish", "x", contract=contract)))
    e.run()
    time.sleep(0.28)
    assert e.run()["status"] == "blocked"
    assert len(d.evidence()["effects"]) == 1
    assert len(d.evidence()["requests"]) == 1
