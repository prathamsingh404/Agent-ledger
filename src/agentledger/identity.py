import hashlib
import json
import math


def canonical(value) -> str:
    def check(x):
        if type(x) is dict:
            for k, v in x.items():
                if type(k) is not str:
                    raise ValueError("non-string key")
                check(v)
        elif type(x) is list:
            for item in x:
                check(item)
        elif type(x) is float:
            if not math.isfinite(x):
                raise ValueError("non-finite")
        elif x is not None and type(x) not in (str, int, bool):
            raise ValueError("non-JSON input")

    check(value)
    s = json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    )
    if len(s.encode()) > 1_048_576:
        raise ValueError("payload exceeds 1 MiB")
    return s


def digest(value) -> str:
    return hashlib.sha256(canonical(value).encode()).hexdigest()
