import pytest

from agentledger.controls import resolve_approval
from agentledger.engine import Engine, plan
from agentledger.provider import Destination
from agentledger.workloads import (
    coding,
    compensation,
    database,
    human,
    long_run,
    model,
    report,
)


@pytest.mark.parametrize(
    "build,last",
    [
        (report, "publish"),
        (coding, "publish"),
        (database, "publish"),
        (human, "publish"),
        (long_run, "9"),
    ],
)
def test_examples(tmp_path, build, last):
    d = Destination(tmp_path / "p", fault="lost" if build == database else "")
    e = Engine(tmp_path / "db", provider=d)
    e.submit("job", build())
    a = e.run()
    if a["status"] == "approval":
        resolve_approval(
            e,
            "job",
            "publish",
            e.db.validate("job")[-1]["data"]["fp"],
            True,
            "reviewer",
        )
    if a["status"] != "completed":
        a = Engine(tmp_path / "db", provider=d).run()
    assert a["status"] == "completed" and last in a["results"]
    if build == report:
        assert a["results"]["review"] == "Study included 17 samples"
        assert len(d.evidence()["calls"]) == 5
        e.submit("undo", compensation(a["results"]["publish"]))
        assert e.run()["status"] == "approval"
        resolve_approval(
            e,
            "undo",
            "withdraw",
            e.db.validate("undo")[-1]["data"]["fp"],
            True,
            "reviewer",
        )
        assert e.run()["status"] == "completed"
        assert len(d.evidence()["effects"]) == 2
    if build == database:
        assert a["results"]["store"] == 10


@pytest.mark.parametrize(
    "faults,status",
    [
        (["lost", "rate"], "completed"),
        (["outage"] * 4, "failed"),
        (["malformed"], "failed"),
    ],
)
def test_script(tmp_path, faults, status):
    d = Destination(tmp_path / "p")
    e = Engine(tmp_path / "e", provider=d)
    e.submit("job", plan(model("m", "ok", faults=faults)))
    while e.run():
        pass
    assert e.inspect("job")["status"] == status
    assert len(d.evidence()["calls"]) == min(3, len(faults) + (status == "completed"))
