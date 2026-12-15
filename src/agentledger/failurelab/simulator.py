"""One operation. No process timing in this model."""

import heapq
import random

from ..effects import Contract, decide


def simulate(seed=42, mode="idempotent", faults=("loss",), ttl=None):
    if any(x not in ("loss", "crash", "expire", "delay", "revoke") for x in faults):
        raise ValueError("fault")
    rng = random.Random(seed)
    events = [(0, "intent")]
    trace: list[list] = []
    count = 0
    authorized = True
    while events:
        t, event = heapq.heappop(events)
        trace.append([len(trace), t, event, count])

        def schedule(name, delay=1, t=t):
            heapq.heappush(events, (t + delay, name))

        if event == "intent":
            schedule("apply", rng.randint(1, 3))
        elif event == "apply":
            count += 1
            if "loss" in faults or "crash" in faults:
                authorized = "revoke" not in faults
                schedule("recover", 100 if "expire" in faults else 1)
            else:
                schedule("complete")
        elif event == "recover":
            action = (
                "send"
                if mode == "blind"
                else decide(Contract(mode, ttl), "unknown", t, authorized)[0]
            )
            if action == "lookup":
                action = "block" if "delay" in faults else "complete"
            schedule(action)
        elif event == "send":
            if mode != "idempotent":
                count += 1
            schedule("complete")
    return dict(
        trace=trace,
        effects=count,
        result="SAFETY_VIOLATION"
        if count > 1
        else "EXPECTED_SAFE_BLOCK"
        if trace[-1][2] == "block"
        else "PASS",
    )


def minimize(seed, mode, faults):
    current = list(faults)
    if simulate(seed, mode, current)["result"] != "SAFETY_VIOLATION":
        raise ValueError("need violation")
    for item in list(current):
        test = current.copy()
        test.remove(item)
        if simulate(seed, mode, test)["result"] == "SAFETY_VIOLATION":
            current = test
    return current
