"""Execute immutable, explicitly versioned sequential plans."""

import json
import re
import time
import uuid

from .identity import canonical, digest
from .storage import Divergence, Store, emit, results, row, validate
from .workers import attempts, heartbeat


class Stale(RuntimeError):
    pass


def resolve(v, done):
    if type(v) is dict:
        if set(v) == {"$"}:
            return done[v["$"]]
        return {k: resolve(x, done) for k, x in v.items()}
    if type(v) is list:
        return [resolve(x, done) for x in v]
    return v


def plan(*steps, version="1"):
    return dict(version=version, steps=list(steps))


def step(name, kind="value", arg=None, **options):
    return dict(name=name, kind=kind, arg=arg, **options)


def demo():
    return plan(
        step("one", arg=1),
        step("two", arg=[{"$": "one"}, 2]),
        step("three", arg={"$": "two"}),
    )


def exhausted_workflow_budget(c, r):
    return row(c, r)["epoch"] > 10000


def move(c, r, status, event, **data):
    current = row(c, r)["status"]
    allowed = {
        "running": {
            "failed",
            "completed",
            "blocked",
            "queued",
            "approval",
            "timer",
            "cancelled",
        },
        "queued": {"cancelled"},
        "blocked": {"queued", "cancelled"},
        "approval": {"queued", "failed", "cancelled"},
        "timer": {"queued", "cancelled"},
    }
    if status not in allowed.get(current, set()):
        raise Stale(current)
    c.execute("update runs set status=?,owner=NULL,expires=0 where id=?", (status, r))
    emit(c, r, event, **data)


class Engine:
    def __init__(
        self,
        path,
        hook=lambda *args: None,
        lease=30,
        provider=None,
        policy="1",
        model=None,
        tools=None,
    ):
        from .tools import registry

        self.tools = registry() if tools is None else tools
        self.model = model
        self.policy = policy
        self.provider = provider
        self.db = Store(path)
        self.hook = hook
        if not 0 < lease <= 86400:
            raise ValueError("lease")
        self.lease = lease
        self.worker = uuid.uuid4().hex

    def submit(self, r, p, due=0):
        if not re.fullmatch("[a-zA-Z0-9_.-]{1,128}", r):
            raise ValueError("run id")
        fp = digest(p)
        names = [s["name"] for s in p["steps"]]
        if (
            not names
            or len(set(names)) != len(names)
            or not all(re.fullmatch("[a-zA-Z0-9_.-]{1,128}", x) for x in names)
        ):
            raise ValueError("step names")
        with self.db.tx() as c:
            old = c.execute("select * from runs where id=?", (r,)).fetchone()
            if old:
                if old["fingerprint"] != fp:
                    raise Divergence(
                        f"{r} seq={old['seq']} version={p['version']} expected={old['fingerprint']} observed={fp}"
                    )
                return
            from .validation import check_plan

            check_plan(self, p)
            if p["version"] != "1":
                raise Divergence("unsupported plan version")
            c.execute(
                "insert into runs(id,plan,fingerprint,status,due,created) values(?,?,?,'queued',?,?)",
                (r, canonical(p), fp, due, time.time()),
            )
            emit(c, r, "Created", plan=fp)

    def inspect(self, r):
        with self.db.tx(False) as c:
            a = row(c, r)
            return dict(
                status=a["status"],
                epoch=a["epoch"],
                due=a["due"],
                results=results(c, r),
            )

    def claim(self, r=None):
        self.hook("before_acquire", r)
        with self.db.tx() as c:
            t = time.time()
            from .controls import wake

            wake(c, r, t)
            a = c.execute(
                """select * from runs where (? is null or id=?) and due<=?
             and (status='queued' or (status='running' and expires<=?))
             order by due,created,id limit 1""",
                (r, r, t, t),
            ).fetchone()
            if not a:
                return None
            r = a["id"]
            events = validate(c, r)
            from .validation import target

            bindings = [x["data"]["target"] for x in events if x["kind"] == "Bound"]
            if bindings and digest(target(self.provider)) != bindings[0]:
                raise Divergence("destination changed")
            program = json.loads(a["plan"])["steps"]
            if any(
                step["kind"] == "parallel"
                or (step["kind"] == "model" and self.model is None)
                for step in program
            ) and not hasattr(self.provider, "count"):
                raise ValueError("scripted models need a call counter")
            if not bindings and any(step["kind"] == "publish" for step in program):
                if self.provider is None:
                    raise ValueError("provider required")
                emit(c, r, "Bound", target=digest(target(self.provider)))
            c.execute(
                "update runs set owner=?,epoch=epoch+1,status='running',expires=? where id=?",
                (self.worker, t + self.lease, r),
            )
            emit(c, r, "Acquired", owner=self.worker)
        self.hook("after_acquire", r)
        return r, a["epoch"] + 1

    def owned(self, c, r, epoch):
        a = row(c, r)
        if (
            a["status"] != "running"
            or a["epoch"] != epoch
            or a["owner"] != self.worker
            or a["expires"] <= time.time()
        ):
            raise Stale(r)
        return a

    def finish(self, c, r, epoch, s, fp, value):
        self.owned(c, r, epoch)
        n = s["name"]
        c.execute("insert into steps values(?,?,?,?)", (r, n, fp, canonical(value)))
        emit(c, r, "CompletedStep", name=n, fingerprint=fp, result=digest(value))
        self.hook("before_commit", n)

    def execute(self, r, epoch):
        with self.db.tx(False) as c:
            p = json.loads(self.owned(c, r, epoch)["plan"])
            done = results(c, r)
        for s in p["steps"]:
            n = s["name"]
            arg = resolve(s["arg"], done)
            fp = digest([s, arg])
            if n in done:
                with self.db.tx(False) as c:
                    if (
                        c.execute(
                            "select fingerprint from steps where run=? and name=?",
                            (r, n),
                        ).fetchone()[0]
                        != fp
                    ):
                        raise Divergence(n)
                continue
            with self.db.tx() as c:
                self.owned(c, r, epoch)
                from .controls import allow

                if not allow(self, c, r, s, fp, arg):
                    return
                if attempts(c, r, n) >= s.get(
                    "attempts", 3
                ) or exhausted_workflow_budget(c, r):
                    unknown = c.execute(
                        "select 1 from effects where run=? and state in ('unknown','dispatched','blocked')",
                        (r,),
                    ).fetchone()
                    move(c, r, "blocked" if unknown else "failed", "Exhausted", name=n)
                    return
                emit(c, r, "Attempt", name=n, fingerprint=fp, attempt=uuid.uuid4().hex)
            self.hook("before_step", n)
            if s["kind"] == "publish":
                from .dispatch import dispatch

                ok, value = dispatch(self, r, epoch, s, arg, fp)
                if not ok:
                    return
                done[n] = value
                self.hook("after_commit", n)
                continue
            if s["kind"] == "parallel":
                from .parallel import gather

                ok, value = gather(self, r, epoch, s, arg)
                if not ok:
                    return
            elif s["kind"] in ("model", "tool"):
                from .tools import invoke

                ok, value = invoke(self, r, epoch, s, arg)
                if not ok:
                    return
            elif s["kind"] in ("local", "value", "timer"):
                value = arg
            else:
                raise ValueError("unregistered step")
            with self.db.tx() as c:
                if s["kind"] == "local":
                    from .effects import operation

                    c.execute(
                        "insert into records values(?,?,?)",
                        (operation(r, n), r, canonical(value)),
                    )
                self.finish(c, r, epoch, s, fp, value)
            done[n] = value
            self.hook("after_commit", n)
        with self.db.tx() as c:
            self.owned(c, r, epoch)
            move(c, r, "completed", "Completed")

    def run(self, r=None):
        token = self.claim(r)
        if token:
            with heartbeat(self, token):
                self.execute(*token)
        return self.inspect(token[0]) if token else None
