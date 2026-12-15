"""Produce a real external commit, drop the response and query by operation."""

from pathlib import Path
from tempfile import TemporaryDirectory

from agentledger.engine import Engine, plan
from agentledger.provider import Destination
from agentledger.workloads import publish


def main():
    with TemporaryDirectory() as tmp:
        path = Path(tmp)
        provider = Destination(path / "publications.db", fault="lost")
        engine = Engine(path / "jobs.db", provider=provider)
        engine.submit("article", plan(publish("17 samples", "reconcile")))
        print("After losing the response", engine.run()["status"])
        recovered = Engine(path / "jobs.db", provider=provider)
        print("After reopening", recovered.run()["status"])
        evidence = provider.evidence()
        print("Creation requests", len(evidence["requests"]))
        print("Publications", len(evidence["effects"]))
        assert len(evidence["effects"]) == len(evidence["requests"]) == 1
        assert recovered.inspect("article")["status"] == "completed"


if __name__ == "__main__":
    main()
