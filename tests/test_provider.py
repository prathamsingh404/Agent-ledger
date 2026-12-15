from concurrent.futures import ThreadPoolExecutor

import pytest

from agentledger.effects import Contract, Rejected, decide
from agentledger.provider import Destination


def test_contract(tmp_path):
    d = Destination(tmp_path / "p")
    with ThreadPoolExecutor(5) as pool:
        assert (
            len(
                {
                    x["receipt"]
                    for x in pool.map(
                        lambda a: d.send("o", "f", "k", {}, str(a)), range(10)
                    )
                }
            )
            == 1
        )
    with pytest.raises(Rejected):
        d.send("o", "b", "k", {}, "new")
    assert len(d.evidence()["requests"]) == 11
    for i in range(2):
        d.send("b", "f", None, {}, str(i))
    assert len(d.evidence()["effects"]) == 3
    assert decide(Contract("idempotent", 10), "unknown", 10)[0] == "block"
    assert decide(Contract("idempotent", 10), "unknown", 9)[0] == "send"
    assert decide(Contract(), "dispatched", 0)[0] == "block"
