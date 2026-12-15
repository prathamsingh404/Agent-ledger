import argparse
import json

from .engine import Engine, demo


def main():
    p = argparse.ArgumentParser(prog="agentledger")
    p.add_argument("--db", default="ledger.db")
    p.add_argument("command", choices=["demo", "run", "status", "validate"])
    p.add_argument("id")
    a = p.parse_args()
    engine = Engine(a.db)
    if a.command == "demo":
        engine.submit(a.id, demo())
    if a.command in ("demo", "run"):
        engine.run(a.id)
    print(
        json.dumps(
            engine.db.validate(a.id)
            if a.command == "validate"
            else engine.inspect(a.id),
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
