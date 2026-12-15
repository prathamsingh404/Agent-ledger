import sqlite3

import pytest

from agentledger.identity import canonical, digest
from agentledger.storage import Store


def test_lock_and_rollback(tmp_path):
    s = Store(tmp_path / "x", 0.02)
    with pytest.raises(sqlite3.OperationalError):
        with s.tx() as c:
            c.execute(
                "insert into runs(id,plan,fingerprint,status,due,created) values('a','{}','h','queued',0,0)"
            )
            with s.tx():
                pytest.fail()
    with s.tx() as c:
        assert not c.execute("select * from runs").fetchall()
        assert c.execute("pragma foreign_keys").fetchone()[0] == 1
        assert c.execute("pragma synchronous").fetchone()[0] == 2


def test_identity():
    assert digest({"a": 2, "b": 1}) == digest({"b": 1, "a": 2})
    for x in (float("nan"), (2,), {1: 2}, b"123", "x" * 1048576):
        with pytest.raises(ValueError):
            canonical(x)
