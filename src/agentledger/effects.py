"""Pure recovery policy. No runtime imports."""

from dataclasses import dataclass
from typing import Literal, Protocol

from .identity import digest


class Rejected(Exception):
    """This attempt definitely had no effect."""


class Provider(Protocol):
    identity: str

    def send(
        self,
        op: str,
        fp: str,
        key: str | None,
        arg: object,
        attempt: str,
        ttl: float | None,
        deadline: float | None,
    ) -> dict: ...
    def lookup(self, op: str, fp: str) -> dict | None: ...


@dataclass(frozen=True)
class Contract:
    mode: Literal[
        "idempotent", "reconcile", "unknown", "non_idempotent", "compensatable"
    ] = "unknown"
    ttl: float | None = None
    policy: str = "1"

    def __post_init__(self):
        if self.mode not in (
            "idempotent",
            "reconcile",
            "unknown",
            "non_idempotent",
            "compensatable",
        ):
            raise ValueError("contract")
        if self.ttl is not None and (self.mode != "idempotent" or not self.ttl > 0):
            raise ValueError("key duration")


def operation(run, name):
    return digest(["operation-v1", run, name])


def decide(contract: Contract, state: str, age: float, authorized=True, receipt=False):
    if state not in ("new", "prepared", "rejected", "dispatched", "unknown", "blocked"):
        raise ValueError(state)
    if receipt:
        return "accept", "verified_receipt"
    if not authorized:
        return "block", "authority_changed"
    if state in ("new", "prepared", "rejected"):
        return "send", "no_prior_application"
    if contract.mode == "reconcile":
        return "lookup", "query_before_retry"
    if contract.mode == "idempotent":
        if age < 0 or (contract.ttl is not None and age >= contract.ttl):
            return "block", "key_horizon"
        return "send", "reuse_key"
    return "block", "uncertain"
