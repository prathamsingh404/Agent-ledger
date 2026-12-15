import pytest

from agentledger.failurelab.process import trial
from agentledger.failurelab.scenarios import Scenario

pytest.importorskip("langgraph.checkpoint.sqlite")


@pytest.mark.parametrize("mode,count", [("idempotent", 1), ("blind", 2)])
def test_graph(mode, count):
    a = trial(Scenario(framework="graph", contract=mode, deadline=40))
    assert a["result"] == ("PASS" if count == 1 else "SAFETY_VIOLATION"), a
    assert len(a["evidence"]["effects"]) == count
    assert len(a["evidence"]["calls"]) == 3
    assert len(a["evidence"]["requests"]) == 2
    if count == 1:
        b = trial(Scenario())
        assert a["evidence"]["effects"] == b["evidence"]["effects"]
