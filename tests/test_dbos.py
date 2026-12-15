import pytest

from agentledger.failurelab.process import trial
from agentledger.failurelab.scenarios import Scenario

pytest.importorskip("dbos")


@pytest.mark.parametrize("mode,total", [("blind", 2), ("idempotent", 1)])
def test_dbos_restart(mode, total):
    trace = trial(Scenario(framework="dbos", contract=mode, deadline=60))
    assert trace["fired"] and trace.get("resumed"), trace
    assert trace["result"] == ("PASS" if total == 1 else "SAFETY_VIOLATION")
    assert len(trace["evidence"]["effects"]) == total
    assert len(trace["evidence"]["requests"]) == 2
    assert len(trace["evidence"]["calls"]) == 3
