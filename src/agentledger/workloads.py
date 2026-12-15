from .engine import plan, step


def ref(n):
    return {"$": n}


def model(n, output, **kwargs):
    return step(n, "model", dict(output=output, **kwargs))


def tool(n, t, arg):
    return step(n, "tool", arg, tool=t, version="1")


def publish(arg, mode="idempotent", **opts):
    return step("publish", "publish", arg, contract={"mode": mode}, **opts)


def report():
    return plan(
        model("plan", "Collect sample totals", tools=[{"name": "retrieve"}]),
        tool("docs", "retrieve", ref("plan")),
        tool("facts", "extract", ref("docs")),
        model("draft", "Study included 17 samples", messages=[ref("facts")]),
        tool("review", "validate", {"report": ref("draft"), "facts": ref("facts")}),
        publish(ref("review"), approval=3600),
    )


def coding():
    return plan(
        step("read", arg="2+2=5"),
        model("proposal", "2+2=4"),
        tool("test", "patch", {"old": ref("read"), "change": ref("proposal")}),
        publish(ref("test")),
    )


def database():
    return plan(
        step("balance", arg=9),
        tool("update", "increase", ref("balance")),
        step("store", "local", ref("update")),
        publish(ref("store"), "reconcile"),
    )


def human():
    return plan(
        model("proposal", "Publish the study"), publish(ref("proposal"), approval=3600)
    )


def long_run(length=10):
    if not 1 <= length <= 500:
        raise ValueError("length")
    return plan(
        *[
            [
                model(str(i), "collect"),
                tool(str(i), "retrieve", {"content": "query"}),
                step(str(i), arg=i),
                step(str(i), "publish", i, contract={"mode": "idempotent"}),
            ][i % 4]
            for i in range(length)
        ]
    )


def parallel(slow="a"):
    return plan(
        step(
            "gather",
            "parallel",
            {
                k: dict(
                    output=v,
                    delay=0.18 if k == slow else 0,
                    faults=["outage"] if k == "c" else [],
                )
                for k, v in zip("abc", ["one", "two", "three"], strict=True)
            },
        )
    )


def compensation(receipt):
    return plan(
        step(
            "withdraw",
            "publish",
            {"withdraw": receipt},
            contract={"mode": "compensatable"},
            approval=600,
            attempts=1,
        )
    )
