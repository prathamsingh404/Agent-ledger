import multiprocessing as mp
import time

import pytest

from agentledger.engine import Divergence, Engine, demo
from agentledger.storage import Corrupt


def stop_at(path, boundary, signal):
    def hook(b, n):
        if b == boundary and n == "one":
            signal.set()
            time.sleep(60)

    Engine(path, hook, 0.35).run("job")


@pytest.mark.parametrize("boundary", ["before_commit", "after_commit"])
def test_kill(tmp_path, boundary):
    path = tmp_path / "db"
    e = Engine(path)
    e.submit("job", demo())
    signal = mp.Event()
    proc = mp.Process(target=stop_at, args=(path, boundary, signal))
    proc.start()
    try:
        assert signal.wait(15)
    finally:
        proc.kill()
        proc.join(10)
    assert proc.exitcode
    committed = boundary == "after_commit"
    assert ("one" in e.inspect("job")["results"]) == committed
    end = time.monotonic() + 4
    while not e.run("job"):
        assert time.monotonic() < end
        time.sleep(0.02)
    assert e.inspect("job")["results"]["three"] == [1, 2]
    events = e.db.validate("job")
    assert (
        sum(v["kind"] == "Attempt" and v["data"]["name"] == "one" for v in events)
        == 2 - committed
    )


def test_backup_and_drift(tmp_path):
    e = Engine(tmp_path / "a")
    p = demo()
    e.submit("run", p)
    e.run()
    e.db.backup(tmp_path / "b")
    assert Engine(tmp_path / "b").db.validate("run") == e.db.validate("run")
    p["steps"].reverse()
    with pytest.raises(Divergence):
        e.submit("run", p)
    with e.db.tx() as c:
        c.execute("update events set payload='{}' where seq=2")
    with pytest.raises(Corrupt):
        e.db.validate("run")
