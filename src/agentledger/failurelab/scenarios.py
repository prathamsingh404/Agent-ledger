from dataclasses import dataclass
from typing import Protocol

from ..identity import canonical


@dataclass(frozen=True)
class Scenario:
    name: str = "critical-window"
    version: int = 1
    seed: int = 42
    framework: str = "ledger"
    contract: str = "idempotent"
    barrier: str = "provider_commit"
    occurrence: int = 1
    deadline: float = 15
    expected_effects: int = 1
    control: str = "normal"
    transport: str = "sqlite"

    def __post_init__(self):
        canonical(vars(self))
        if (
            self.version != 1
            or not isinstance(self.name, str)
            or not self.name
            or type(self.seed) is not int
            or type(self.occurrence) is not int
            or not 1 <= self.occurrence <= 20
            or not 0 < self.deadline <= 120
            or type(self.expected_effects) is not int
            or self.expected_effects not in (1, 2)
            or type(self.deadline) not in (float, int)
            or type(self.version) is not int
            or self.transport not in ("http", "sqlite")
            or self.control not in ("normal", "wrong_body", "missing_write")
        ):
            raise ValueError("scenario fields")
        if self.contract not in ("unknown", "idempotent", "reconcile", "blind"):
            raise ValueError("contract")
        if self.framework not in ("ledger", "memory", "checkpoint", "graph", "dbos"):
            raise ValueError("framework")
        if not isinstance(self.barrier, str):
            raise ValueError("barrier")


class Adapter(Protocol):
    def __call__(self, path, scenario: Scenario, destination, hook) -> dict: ...


COMMON = {"none", "random", "ready", "provider_commit", "after_response", "after_plan"}
LEDGER = {
    "before_acquire",
    "after_acquire",
    "before_step",
    "before_intent_commit",
    "after_intent",
    "before_dispatch",
    "before_commit",
    "after_commit",
    "before_renew",
}


def capabilities(framework):
    return sorted(COMMON | (LEDGER if framework == "ledger" else set()))


def supported(s):
    if s.transport == "http" and (
        s.framework != "ledger" or s.barrier != "provider_commit"
    ):
        return False
    if s.expected_effects == 2 and s.framework not in (
        "ledger",
        "checkpoint",
        "memory",
    ):
        return False
    if s.control != "normal" and s.framework not in ("memory", "checkpoint"):
        return False
    return s.barrier in capabilities(s.framework) and (
        (s.framework == "ledger" and s.contract != "blind")
        or (s.framework != "ledger" and s.contract in ("blind", "idempotent"))
    )
