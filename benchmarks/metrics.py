"""Derived counts and dispersion. Counts include unsafe application controls."""

import sys
from pathlib import Path
from statistics import median, quantiles

from agentledger.campaign import rows


def metrics(path):
    trials = rows(path, "trials")
    fire = [x for x in trials if x["fired"]]
    print("# Pilot diagnostics\n")
    print(
        f"Of {len(trials)} measured cases, {len(fire)} triggered process termination. Among those, {sum(a['status'] == 'completed' for a in fire)} reached completed status and {sum(a['result'] == 'PASS' for a in fire)} both completed and passed the safety oracle."
    )
    print(
        f"\nExtra creation requests above one per case numbered {sum(max(0, len(a['evidence']['requests']) - 1) for a in trials)}. Extra physical effects numbered {sum(max(0, len(a['evidence']['effects']) - 1) for a in trials)}. Cases ending blocked numbered {sum(a['status'] == 'blocked' for a in trials)}."
    )
    print(
        "\n| Workers | Steps | Median ms | p95 ms | Transactions | Payload bytes/step | Median final DB bytes |\n|---:|---:|---:|---:|---:|---:|---:|"
    )
    batches = rows(path, "batches")
    for n in sorted({x["workers"] for x in batches}):
        group = [x for x in batches if x["workers"] == n]
        durations = [1000 * t for x in group for t in x["step_seconds"]]
        print(
            f"| {n} | {len(durations)} | {median(durations):.2f} | {quantiles(durations, n=100, method='inclusive')[94]:.2f} | {sum(a['transactions'] for a in group)} | {sum(x['payload_bytes'] for x in group) / len(durations):.1f} | {median(x['database_bytes'] for x in group):.0f} |"
        )
    print(
        "\nEach step duration starts after durable admission and ends after result commit. Each batch uses a new database. Event payload size excludes indexes and row overhead. Transactions count committed workflow transactions during batch execution, including reads and empty polls. Provider transactions are separate. Timings within a workflow are correlated."
    )


if __name__ == "__main__":
    metrics(Path(sys.argv[1]))
