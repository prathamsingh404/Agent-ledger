import pytest

from agentledger.engine import Divergence, Engine, plan, step
from agentledger.provider import Destination, DestinationChanged
from agentledger.workloads import model, publish


def test_generation_swap(tmp_path):
    d = Destination(tmp_path / "p", fault="lost")
    e = Engine(tmp_path / "e", provider=d)
    e.submit("r", plan(publish("one")))
    e.run()
    (tmp_path / "p").rename(tmp_path / "old")
    replacement = Destination(tmp_path / "p")
    with pytest.raises(Divergence):
        Engine(tmp_path / "e", provider=replacement).run()
    with pytest.raises(DestinationChanged):
        d.send("op", "fp", "key", "body", "try")
    assert len(Destination(tmp_path / "old").evidence()["effects"]) == 1
    assert not replacement.evidence()["requests"]


def test_script_isolation(tmp_path):
    d = Destination(tmp_path / "p")
    e = Engine(tmp_path / "e", provider=d)
    for name in ("r1", "r2"):
        e.submit(name, plan(model("same", "ok", faults=["lost"])))
        assert e.run(name)["status"] == "queued"
        assert e.run(name)["results"]["same"]["request"] == 2


def test_invalid_tool_or_model_does_not_stall(tmp_path):
    class Bad:
        def generate(self, *args):
            return []

    e = Engine(tmp_path / "e", model=Bad())
    for name, s in [
        ("bad", step("m", "model", {})),
        ("empty", step("read", "tool", [], tool="extract")),
    ]:
        e.submit(name, plan(s))
        assert e.run(name)["status"] == "failed"
