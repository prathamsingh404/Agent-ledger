import pytest

from agentledger.failurelab.audit import audit
from agentledger.failurelab.process import trial
from agentledger.failurelab.scenarios import Scenario


@pytest.mark.parametrize(
    "mode,n", [("idempotent", 2), ("reconcile", 1), ("unknown", 1)]
)
def test_http_boundary(mode, n):
    a = trial(Scenario(transport="http", contract=mode, deadline=30))
    assert a["fired"] and len(a["at_kill"]["effects"]) == 1
    report = audit(a)
    assert report["consistent"], report
    assert report["result"] == ("EXPECTED_SAFE_BLOCK" if mode == "unknown" else "PASS")
    assert report["requests"] == n and report["writes"] == 1
