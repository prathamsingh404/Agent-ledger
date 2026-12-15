import multiprocessing as mp
import time

from agentledger.controls import resolve_approval
from agentledger.engine import Engine
from agentledger.provider import Destination
from agentledger.workloads import report


def run(path, signal):
    Engine(path / "db", provider=Destination(path / "p")).run()
    signal.set()
    time.sleep(60)


def vote(path, fp):
    resolve_approval(Engine(path / "db"), "job", "publish", fp, True, "offline")


def test_approval_kill(tmp_path):
    d = Destination(tmp_path / "p")
    e = Engine(tmp_path / "db", provider=d)
    e.submit("job", report())
    signal = mp.Event()
    p = mp.Process(target=run, args=(tmp_path, signal))
    p.start()
    try:
        assert signal.wait(15)
    finally:
        p.kill()
        p.join(10)
    assert p.exitcode
    grant = mp.Process(
        target=vote, args=(tmp_path, e.db.validate("job")[-1]["data"]["fp"])
    )
    grant.start()
    grant.join(15)
    if grant.is_alive():
        grant.kill()
        grant.join()
    assert grant.exitcode == 0
    before = e.inspect("job")["results"]["draft"]
    assert e.run()["results"]["draft"] == before
    assert len(d.evidence()["calls"]) == 5
    assert len(d.evidence()["effects"]) == 1
