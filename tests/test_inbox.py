import pytest

from agentledger.controls import cancel
from agentledger.engine import Engine, plan
from agentledger.operations import inbox, sweep
from agentledger.provider import Destination
from agentledger.workloads import publish


def test_triage(tmp_path):
    d = Destination(tmp_path / "p", fault="lost")
    e = Engine(tmp_path / "e", provider=d)
    for name in ("a", "b", "c"):
        e.submit(
            name,
            plan(
                publish(
                    "private", "unknown", **({"approval": 60} if name == "b" else {})
                )
            ),
        )
        e.run(name)
    cancel(e, "c")
    assert len(inbox(e, 1)) == 1
    assert [x["id"] for x in inbox(e, after="a")] == ["b", "c"]
    assert "private" not in str(inbox(e))
    assert sweep(e)["checked"] == 2
    assert e.inspect("a")["status"] == "queued"
    assert e.inspect("c")["status"] == "cancelled"
    assert [x["id"] for x in inbox(e)] == ["b"]
    assert e.run("a")["status"] == "completed"
    assert len(d.evidence()["requests"]) == 2
    assert not sweep(e)["checked"]
    with pytest.raises(ValueError):
        inbox(e, 0)


def test_no_proof(tmp_path):
    d = Destination(tmp_path / "p", fault="lost", visibility=100)
    e = Engine(tmp_path / "e", provider=d)
    e.submit("r", plan(publish("private", "unknown")))
    e.run()
    assert sweep(e)["remaining_in_batch"] == 1
    assert inbox(e)[0]["status"] == "blocked"
    assert len(d.evidence()["requests"]) == 1
    assert (
        sweep(Engine(tmp_path / "e", provider=Destination(tmp_path / "other")))[
            "items"
        ][0]["outcome"]
        == "Divergence"
    )
