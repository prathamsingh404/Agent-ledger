import json
import subprocess
import sys


def test_cli(tmp_path):
    def cli(*args, code=0):
        p = subprocess.run(
            [
                sys.executable,
                "-m",
                "agentledger.cli",
                "--db",
                str(tmp_path / "run"),
                *args,
            ],
            capture_output=True,
            text=True,
            timeout=20,
        )
        assert p.returncode == code, p.stderr
        return json.loads(p.stdout) if not code else p.stderr

    assert cli("doctor")["settings"]["foreign_keys"] == 1
    cli("submit", "r", "report")
    assert cli("run", "r")["status"] == "approval"
    pending = cli("approvals", "r")[0]
    assert (
        cli("vote", "r", "publish", pending["fp"], "approve", "--actor", "operator")[
            "vote"
        ]
        == "granted"
    )
    assert cli("run", "r")["status"] == "completed"
    assert cli("effects", "r")[0]["state"] == "confirmed"
    assert cli("metrics", "r")["CompletedStep"] == 6
    assert cli("fault", "simulate")["result"] == "PASS"
    assert "missing" in cli("status", "missing", code=2)
