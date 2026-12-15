import multiprocessing as mp
import time

import pytest

from agentledger.engine import Engine, plan, step
from agentledger.provider import Destination


def publish(path, mode, signal):
    def hook(b, n):
        if b == "provider_commit":
            signal.set()
            time.sleep(60)

    provider = Destination(path / "p", hook)
    engine = Engine(path / "db", provider=provider, lease=0.4)
    engine.submit("r", plan(step("post", "publish", "text", contract={"mode": mode})))
    engine.run()


@pytest.mark.parametrize("mode", ["idempotent", "unknown", "unsafe"])
def test_external_kill(tmp_path, mode):
    signal = mp.Event()
    p = mp.Process(
        target=publish, args=(tmp_path, "unknown" if mode == "unsafe" else mode, signal)
    )
    p.start()
    try:
        assert signal.wait(15)
    finally:
        p.kill()
        p.join(10)
    assert p.exitcode
    d = Destination(tmp_path / "p")
    first = d.evidence()["requests"][0]
    e = Engine(tmp_path / "db", provider=d)
    assert not e.inspect("r")["results"]
    if mode == "unsafe":
        d.send(first["op"], first["fp"], None, "text", "retry")
    else:
        end = time.monotonic() + 4
        while not e.run():
            assert time.monotonic() < end
            time.sleep(0.03)
        assert e.inspect("r")["status"] == (
            "completed" if mode == "idempotent" else "blocked"
        )
    assert len(d.evidence()["effects"]) == 1 + (mode == "unsafe")
