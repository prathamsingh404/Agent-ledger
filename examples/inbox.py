"""Recover a real committed publication without reissuing the creation request."""

from pathlib import Path
from tempfile import TemporaryDirectory

from agentledger.engine import Engine, plan
from agentledger.operations import inbox, sweep
from agentledger.provider import Destination
from agentledger.workloads import publish


def main():
    with TemporaryDirectory() as folder:
        root = Path(folder)
        destination = Destination(root / "publisher.db", fault="lost")
        worker = Engine(root / "agent.db", provider=destination)
        worker.submit("study", plan(publish("Sample report", "unknown")))
        first = worker.run("study")
        print("After losing the reply", first["status"])
        print("Waiting for review", len(inbox(worker)))
        operator = Engine(
            root / "agent.db", provider=Destination(root / "publisher.db")
        )
        print("Receipt lookup", sweep(operator)["items"][0]["outcome"])
        print("After resuming", operator.run("study")["status"])
        actual = destination.evidence()
        print("Creation requests", len(actual["requests"]))
        print("Publications", len(actual["effects"]))
        assert first["status"] == "blocked" and not inbox(operator)
        assert operator.inspect("study")["status"] == "completed"
        assert len(actual["requests"]) == len(actual["effects"]) == 1


if __name__ == "__main__":
    main()
