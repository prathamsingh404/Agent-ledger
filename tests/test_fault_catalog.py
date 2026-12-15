import sqlite3

import pytest

from agentledger.controls import cancel, reconcile
from agentledger.engine import Divergence, Engine, Stale, plan, step
from agentledger.provider import Destination
from agentledger.storage import Corrupt
from agentledger.tools import patch
from agentledger.workloads import publish


def test_missing_intent(tmp_path):
    d = Destination(tmp_path / "p", fault="lost")
    e = Engine(tmp_path / "db", provider=d)
    e.submit("a", plan(publish("body")))
    e.run()
    with e.db.tx() as c:
        c.execute("delete from effects")
    with pytest.raises(Corrupt):
        e.run()
    assert len(d.evidence()["effects"]) == 1


def test_disconnected(tmp_path):
    e = Engine(tmp_path / "db")
    c = e.db.connect()
    c.execute("begin immediate")
    e_id = "invalid"
    c.execute(
        "insert into runs(id,plan,fingerprint,status,due,created) values(?, '{}','a','queued',0,0)",
        (e_id,),
    )
    c.close()
    with pytest.raises(sqlite3.ProgrammingError):
        c.commit()
    assert not e.run()


def test_bad_artifact():
    with pytest.raises(ValueError):
        patch({"old": "bad", "change": {"content": "../../etc"}})


@pytest.mark.parametrize("when", ["queued", "retry", "local"])
def test_stop(tmp_path, when):
    d = Destination(tmp_path / "p", fault="reject")
    e = Engine(tmp_path / "db", provider=d)
    e.submit("r", plan(step("x", arg=1), publish("body", base=1)))
    if when == "retry":
        e.run()
    if when == "local":
        e.hook = lambda b, n: cancel(e, "r") if b == "before_step" else None
        with pytest.raises(Stale):
            e.run()
    else:
        cancel(e, "r")
    assert not Engine(tmp_path / "db", provider=d).run()
    assert not d.evidence()["effects"]


def test_receipt_scope(tmp_path):
    d = Destination(tmp_path / "p", fault="lost")
    e = Engine(tmp_path / "db", provider=d)
    e.submit("r", plan(publish("body", "unknown")))
    e.run()
    with pytest.raises(Divergence):
        reconcile(
            Engine(tmp_path / "db", provider=Destination(tmp_path / "other")),
            "r",
            "publish",
        )
    assert reconcile(e, "r", "publish")
    assert e.run()["status"] == "completed"
    assert len(d.evidence()["requests"]) == 1
