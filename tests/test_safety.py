import pytest

from agentledger.controls import resolve_approval
from agentledger.engine import Divergence, Engine, plan, step
from agentledger.failurelab.oracle import violations
from agentledger.provider import Destination
from agentledger.tools import Tool
from agentledger.workloads import publish


def test_adapter_change(tmp_path):
    d = Destination(tmp_path / "p", fault="lost")
    e = Engine(tmp_path / "e", provider=d)
    e.submit("r", plan(publish("demo")))
    e.run()
    with pytest.raises(Divergence):
        Engine(tmp_path / "e", provider=Destination(tmp_path / "else")).run()
    assert len(d.evidence()["effects"]) == 1


def test_bad_input(tmp_path):
    e = Engine(tmp_path / "e")
    for s in (
        step("x", "bogus"),
        step("x", arg={"$": "x"}),
        step("x", attempts=-1),
        step("y", "timer", -1),
        step("z", approval=0),
    ):
        with pytest.raises(ValueError):
            e.submit("r", plan(s))
    with pytest.raises(ValueError):
        Tool("x", "1", str, int, lambda x: x).invoke("x")
    with pytest.raises(ValueError):
        Tool("x", "1", str, int, len).invoke(2)


def test_policy_retry(tmp_path):
    d = Destination(tmp_path / "p", fault="lost")
    e = Engine(tmp_path / "e", provider=d)
    e.submit("r", plan(publish("demo", approval=30)))
    e.run()
    resolve_approval(
        e, "r", "publish", e.db.validate("r")[-1]["data"]["fp"], True, "human"
    )
    e.run()
    assert Engine(tmp_path / "e", policy="new", provider=d).run()["status"] == "blocked"
    assert len(d.evidence()["requests"]) == 1


def test_negative_oracle(tmp_path):
    d = Destination(tmp_path / "p")
    e = Engine(tmp_path / "e", provider=d)
    e.submit("r", plan(publish("demo")))
    result = e.run()
    events = e.db.validate("r")
    changed = d.evidence()
    changed["requests"].append(dict(changed["requests"][0], k="fresh"))
    result["results"]["publish"] = "different"
    events[-1]["epoch"] = 0
    assert set(violations(changed, result, events)) >= {"I3", "I4", "I5"}
