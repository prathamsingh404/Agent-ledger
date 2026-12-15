"""Read-only and pure handlers. External mutations use dispatch instead."""

import http.client
import json
import random
import tempfile
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from .identity import canonical


class Model(Protocol):
    def generate(self, name: str, request: dict) -> dict: ...


class Mock:
    def __init__(self, destination):
        self.destination = destination

    def generate(self, name, request):
        i = self.destination.count(name, "model")
        time.sleep(
            random.Random(request.get("seed", 42) + i).random()
            * request.get("delay", 0)
        )
        faults = request.get("faults", [])
        fault = faults[i - 1] if i <= len(faults) else ""
        if fault == "lost":
            raise TimeoutError()
        if fault in ("rate", "outage"):
            raise ConnectionError(fault)
        if fault == "malformed":
            raise ValueError("model format")
        return {
            "provider": "mock",
            "model": "script-v1",
            "content": request["output"],
            "tools": request.get("tools", []),
            "finish": "stop",
            "request": i,
            "tokens": None,
        }


class Ollama:
    def __init__(self, model):
        self.model = model

    def generate(self, name, request):
        conn = http.client.HTTPConnection("127.0.0.1", 11434, timeout=60)
        try:
            conn.request(
                "POST",
                "/api/chat",
                canonical(
                    dict(
                        model=self.model,
                        messages=request["messages"],
                        stream=False,
                        options=request.get("options", {}),
                    )
                ).encode(),
                {"Content-Type": "application/json"},
            )
            resp = conn.getresponse()
            if resp.status != 200:
                raise ConnectionError()
            data = json.loads(resp.read(1048576))
            return {
                "provider": "ollama",
                "model": self.model,
                "content": data["message"]["content"],
                "tools": data["message"].get("tool_calls", []),
                "tokens": data.get("eval_count"),
                "finish": data.get("done_reason"),
            }
        finally:
            conn.close()


@dataclass(frozen=True)
class Tool:
    name: str
    version: str
    input_type: type
    output_type: type
    fn: Callable
    effect: str = "pure"
    timeout: float = 10

    def invoke(self, arg):
        if type(arg) is not self.input_type or self.effect not in ("pure", "read"):
            raise ValueError("tool input or effect")
        start = time.monotonic()
        value = self.fn(arg)
        if time.monotonic() - start > self.timeout:
            raise TimeoutError
        if type(value) is not self.output_type:
            raise ValueError("tool output")
        return value


def patch(data):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "sum.txt"
        path.write_text("2+2=5")
        if path.read_text() != data["old"] or data["change"]["content"] != "2+2=4":
            raise ValueError("invalid patch")
        path.write_text(data["change"]["content"])
        if path.read_text() != "2+2=" + str(2 + 2):
            raise ValueError("fixture failed")
        return {"summary": "arithmetic fixture passed", "file": path.name}


def validate_report(d):
    if d["facts"] not in d["report"]["content"]:
        raise ValueError("missing evidence")
    return d["report"]["content"]


def registry():
    tools = [
        Tool(
            "retrieve",
            "1",
            dict,
            list,
            lambda x: ["A: 17 samples", "B: 2 excluded"] if x["content"] else [],
            "read",
        ),
        Tool("extract", "1", list, str, lambda x: x[0].split(": ")[1]),
        Tool("validate", "1", dict, str, validate_report),
        Tool("patch", "1", dict, dict, patch),
        Tool("increase", "1", int, int, lambda x: x + 1),
    ]
    return {(t.name, t.version): t for t in tools}


def invoke(e, r, epoch, s, arg):
    from .engine import move
    from .storage import emit
    from .workers import retry

    n = s["name"]
    try:
        if s["kind"] == "model":
            m = e.model or Mock(e.provider)
            value = m.generate(f"{r}/{n}" if isinstance(m, Mock) else n, arg)
            if not isinstance(value, dict):
                raise ValueError("invalid model response")
            if (
                type(value.get("content")) is not str
                or type(value.get("tools")) is not list
            ):
                raise ValueError("model output")
        else:
            tool = e.tools[s["tool"], s.get("version", "1")]
            if e.provider is not None and hasattr(e.provider, "count"):
                e.provider.count(f"{r}/{n}", "tool")
            value = tool.invoke(arg)
        canonical(value)
        return True, value
    except (TimeoutError, ConnectionError, ValueError, LookupError, TypeError) as ex:
        with e.db.tx() as c:
            e.owned(c, r, epoch)
            emit(
                c,
                r,
                "CallFailed",
                name=n,
                error=type(ex).__name__,
                billing="unknown" if isinstance(ex, TimeoutError) else "unverified",
            )
            if isinstance(ex, (TimeoutError, ConnectionError)):
                retry(c, r, s)
            else:
                move(c, r, "failed", "InvalidOutput")
        return False, None
