from agentledger.failurelab.simulator import simulate,minimize
from agentledger.failurelab.scenarios import Scenario,supported
import pytest

def test_sim():
    for seed in range(50):
        assert simulate(seed)==simulate(seed)
        assert simulate(seed,"blind")["result"]=="SAFETY_VIOLATION"
        assert simulate(seed,"idempotent",["expire","loss"],10)["result"]=="EXPECTED_SAFE_BLOCK"
    assert minimize(3,"blind",["delay","loss","expire"])==["loss"]
    assert not supported(Scenario(barrier="imaginary"))
    with pytest.raises(ValueError):Scenario(occurrence=0)
