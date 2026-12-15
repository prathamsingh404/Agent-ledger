"""Reject unsupported requests before accepting the first attempt."""

from .effects import Contract


def check_plan(e, p):
    from .engine import resolve

    if set(p) != {"steps", "version"} or not 1 <= len(p["steps"]) <= 1000:
        raise ValueError("plan bounds")
    known: dict[str, object] = {}
    for s in p["steps"]:
        kind = s["kind"]
        if kind not in {
            "publish",
            "value",
            "timer",
            "tool",
            "local",
            "model",
            "parallel",
        }:
            raise ValueError("unknown step")
        if set(s) - {
            "kind",
            "name",
            "arg",
            "attempts",
            "base",
            "jitter",
            "approval",
            "contract",
            "tool",
            "version",
        }:
            raise ValueError("unknown parameter")
        if (
            type(s.get("attempts", 3)) is not int
            or not 1 <= s.get("attempts", 3) <= 100
        ):
            raise ValueError("attempts")
        for k, limit in [("base", 60), ("jitter", 1), ("approval", 31536000)]:
            if k in s and (
                type(s[k]) not in (int, float)
                or not 0 <= s[k] <= limit
                or (k == "approval" and not s[k])
            ):
                raise ValueError(k)
        arg = s["arg"]
        if kind == "timer" and (
            type(arg) not in (int, float) or not 0 <= arg <= 31536000
        ):
            raise ValueError("timer")
        if kind == "publish":
            Contract(**s.get("contract", {}))
        if kind == "tool" and (s["tool"], s.get("version", "1")) not in e.tools:
            raise ValueError("unregistered tool")
        if kind == "parallel" and (type(arg) is not dict or not 1 <= len(arg) <= 32):
            raise ValueError("branches")
        if kind in ("model", "parallel"):
            for request in [arg] if kind == "model" else arg.values():
                if type(request) is not dict or not 0 <= request.get("delay", 0) <= 60:
                    raise ValueError("model")
                if kind == "parallel" or e.model is None:
                    if not isinstance(request.get("output"), str):
                        raise ValueError("mock output")
        try:
            resolve(arg, known)
        except (KeyError, TypeError) as ex:
            raise ValueError("unknown reference") from ex
        known[s["name"]] = None


def target(provider):
    if provider is None:
        return None
    name = getattr(provider, "identity", None)
    if not isinstance(name, str) or not name:
        raise ValueError("stable provider identity required")
    return name
