import pytest

from agentledger.failurelab.audit import audit
from agentledger.failurelab.process import trial
from agentledger.failurelab.scenarios import Scenario


@pytest.mark.parametrize(
    "control,issue",
    [
        ("normal", None),
        ("wrong_body", "WRONG_BODY"),
        ("missing_write", "MISSING_WRITE"),
    ],
)
def test_oracle(control, issue):
    a = trial(Scenario(framework="checkpoint", expected_effects=2, control=control))
    report = audit(a)
    assert report["consistent"]
    if issue:
        assert report["result"] == "SAFETY_VIOLATION" and issue in report["violations"]
        if issue == "WRONG_BODY":
            assert report["writes"] == 2
    else:
        assert report["result"] == "PASS"
    a["result"] = "invented"
    assert not audit(a)["consistent"]


def test_second_window():
    a = trial(Scenario(expected_effects=2, occurrence=2))
    r = audit(a)
    assert r["consistent"] and r["result"] == "PASS"
    assert (r["requests"], r["writes"], r["receipts"]) == (3, 2, 2)
    a["evidence"]["effects"][0]["body_digest"] = "wrong"
    assert "WRONG_BODY" in audit(a)["violations"]
    assert not audit(a)["consistent"]


def test_orphan():
    a = trial(Scenario(contract="unknown"))
    r = audit(a)
    assert r["consistent"] and r["result"] == "EXPECTED_SAFE_BLOCK"
    assert r["writes"] == 1 and not r["receipts"]
