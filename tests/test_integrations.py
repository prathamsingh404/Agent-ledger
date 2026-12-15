import threading

import pytest

from agentledger.engine import Engine, plan
from agentledger.provider import Destination
from agentledger.service import HTTP, server
from agentledger.workloads import parallel, publish


@pytest.mark.parametrize("fault", ["lost", "invalid"])
def test_http(tmp_path, fault):
    path = tmp_path / "http"
    with server(path, fault=fault) as httpd:
        t = threading.Thread(target=httpd.serve_forever)
        t.start()
        try:
            e = Engine(tmp_path / "db", provider=HTTP(httpd.server_port))
            e.submit("job", plan(publish({"a": 2}, "reconcile")))
            assert e.run()["status"] == "queued"
            assert e.run()["status"] == "completed"
            assert len(Destination(path).evidence()["effects"]) == 1
        finally:
            httpd.shutdown()
            t.join()


@pytest.mark.parametrize("slow", ["a", "b"])
def test_parallel(tmp_path, slow):
    d = Destination(tmp_path / "p")
    e = Engine(tmp_path / "db", provider=d)
    e.submit("job", parallel(slow))
    assert e.run()["status"] == "queued"
    out = e.run()["results"]["gather"]
    assert [x["content"] for x in out] == ["one", "two", "three"]
    assert len(d.evidence()["calls"]) == 4
    assert len([v for v in e.db.validate("job") if v["kind"] == "BranchDone"]) == 3
