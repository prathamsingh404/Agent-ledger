import pytest

from agentledger.engine import Engine, plan, step
from agentledger.provider import Destination


@pytest.mark.parametrize(
    "mode,expected,req",
    [
        ("idempotent", "completed", 2),
        ("non_idempotent", "blocked", 1),
        ("reconcile", "completed", 1),
    ],
)
def test_loss(tmp_path, mode, expected, req):
    p = Destination(tmp_path / "p", fault="lost")
    e = Engine(tmp_path / "e", provider=p)
    e.submit("r", plan(step("publish", "publish", {"x": 1}, contract={"mode": mode})))
    e.run()
    p.fault = ""
    e.run()
    assert e.inspect("r")["status"] == expected
    assert len(p.evidence()["requests"]) == req
    assert len(p.evidence()["effects"]) == 1
    e.db.validate("r")


def test_local(tmp_path):
    def hook(b, n):
        if b == "before_commit":
            raise RuntimeError

    e = Engine(tmp_path / "e", hook, lease=0.05)
    e.submit("a", plan(step("write", "local", 3)))
    with pytest.raises(RuntimeError):
        e.run()
    with e.db.tx() as c:
        assert not c.execute("select * from records").fetchall()
        assert not c.execute("select * from steps").fetchall()
        c.execute("update runs set expires=0")
    assert Engine(tmp_path / "e").run()["status"] == "completed"
    assert not Engine(tmp_path / "e").run()
    with e.db.tx() as c:
        assert c.execute("select count(*) from records").fetchone()[0] == 1
