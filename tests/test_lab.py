import pytest

from agentledger.failurelab.process import export, replay, trial
from agentledger.failurelab.scenarios import Scenario


@pytest.mark.parametrize(
    "framework,mode,expected",
    [
        ("memory", "blind", "SAFETY_VIOLATION"),
        ("checkpoint", "blind", "SAFETY_VIOLATION"),
        ("ledger", "unknown", "EXPECTED_SAFE_BLOCK"),
        ("ledger", "reconcile", "PASS"),
        ("ledger", "idempotent", "PASS"),
    ],
)
def test_lab(framework, mode, expected):
    result = trial(Scenario(framework=framework, contract=mode))
    assert result["result"] == expected, result
    assert result["fired"] and len(result["at_kill"]["effects"]) == 1
    assert len(result["evidence"]["calls"]) == (6 if framework == "memory" else 3)


def test_reproduce(tmp_path):
    path = tmp_path / "trace"
    assert export(Scenario(barrier="before_dispatch"), path) == "PASS"
    assert replay(path)["same_class"]
    assert trial(Scenario(occurrence=2))["result"] == "INCONCLUSIVE"
    assert trial(Scenario(barrier="missing"))["result"] == "UNSUPPORTED_SCENARIO"
