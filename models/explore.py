"""Finite asynchronous interleavings, two single-acquisition workers."""

import json
import sys
from collections import deque
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class State:
    owner: int = 0
    expired: bool = False
    a: str = "idle"
    b: str = "idle"
    intent: bool = False
    admitted: bool = False
    effects: int = 0
    result: int = 0
    grant: int = 1
    fault: str = ""


def edges(s, keyed, unsafe):
    if s.owner == 0:
        yield "claim A", replace(s, owner=1, a="start")
    if s.owner == 1 and not s.result:
        if not s.expired:
            yield "lease expires", replace(s, expired=True)
        else:
            yield "claim B", replace(s, owner=2, b="start", expired=False)
    if s.grant == 1:
        yield "change binding", replace(s, grant=2)
    for i, name in enumerate(("a", "b"), 1):
        phase = getattr(s, name)
        active = s.owner == i and not s.expired and not s.result

        def step(to, name=name, **kw):
            return replace(s, **{name: to}, **kw)

        if phase == "start" and active:
            yield name + " prepare", step("prepared", intent=True)
        if phase == "prepared" and active:
            ambiguous = s.admitted and not keyed
            if (not ambiguous or unsafe == "retry") and (
                s.grant == 1 or unsafe == "approval"
            ):
                error = (
                    "unauthorized"
                    if s.grant != 1
                    else "ambiguous retry"
                    if ambiguous
                    else ""
                )
                yield name + " dispatch", step("sent", admitted=True, fault=error)
        if phase == "sent":
            # A delayed request can arrive even after takeover or completion.
            total = 1 if keyed and unsafe != "dedup" else s.effects + 1
            yield (
                name + " provider applies",
                step("reply", effects=total, fault="duplicate" if total > 1 else ""),
            )
        if phase == "reply":
            yield name + " lose reply", step("lost")
            if active or unsafe == "fence":
                error = "overwritten" if s.result else "stale" if not active else ""
                yield name + " commit", step("done", result=i, fault=error)


def explore(keyed, unsafe=""):
    q = deque([(State(), [])])
    seen = {State()}
    failures = {}
    transitions = 0
    while q:
        s, path = q.popleft()
        for label, t in edges(s, keyed, unsafe):
            transitions += 1
            if t.fault:
                failures.setdefault(t.fault, path + [label])
            elif t not in seen:
                seen.add(t)
                q.append((t, path + [label]))
    return dict(
        keyed=keyed,
        unsafe=unsafe,
        states=len(seen),
        transitions=transitions,
        failures=failures,
    )


if __name__ == "__main__":
    print(
        json.dumps(
            dict(
                python=sys.version.split()[0],
                checker="BFS-1",
                workers=2,
                steps=1,
                runs=[
                    explore(k, u)
                    for k, u in [
                        (True, ""),
                        (False, ""),
                        (True, "fence"),
                        (True, "dedup"),
                        (False, "retry"),
                        (True, "approval"),
                    ]
                ],
            ),
            indent=2,
        )
    )
