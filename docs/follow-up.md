# Follow-up review · 15 December 2026

## What changed after the original candidate

The first 72 tests passed on the original checkout. Additional tests exposed gaps. [Research notes](research/recovery-review.md) explain how these cases relate to current work. The [original pilot](report.md) remains a separate artifact.

| Reproduction | Failure or limitation | Current protection |
|---|---|---|
| Replace the publisher database at the same path after it lost a reply | Two publications across the two files | The client binds a generation and the synthetic destination checks it during a transaction. See test_review.py. |
| Run the same model step name in two jobs with the first reply scripted to fail | The second job skipped its own first fault | Scope invocation counters to the run and step |
| Give the old oracle one unrelated destination row | Counting could accept a wrong publication | Compare operation, request key, content, order and matching receipt in the format 2 oracle |
| Return an invalid model result or feed an empty list to extraction | A Python error could leave the job running until lease expiry | Record invalid output and fail the job. Other unexpected handler exceptions still need supervision. |
| Remove a receipt or change saved evidence | An offline reader previously needed to trust the recorded verdict | Recompute checks from saved evidence and check trace hashes against a manifest |

## Independent checks

Run `uv run --no-sync agentledger fault verify-suite results/recovery-suite`. The [suite](../results/recovery-suite/manifest.json) ran at 0b18bf4 on WSL2. Seven standard cases and four optional framework cases matched expectations. The two DBOS tests and two LangGraph tests compared applications with and without a stable publication key. Each application recovered its original preparation, made two creation requests, and produced one row with the key or two without. A single trial per combination is a regression example. It provides no performance ranking.

The HTTP trial uses a publisher thread in the parent process with its own SQLite file. A notification is sent after the transaction commits. The publisher waits while the parent kills the blocked client. The server stays up. The replacement reads a receipt over loopback. This isolates client death from server death. The experiment does not emulate remote partitions or distributed database failover.

The multi-write control demonstrates why counting rows is insufficient. It stores two rows and returns two receipts. One stored body has the wrong digest, so the checker finds WRONG_BODY. A separate negative control claims a receipt for an absent row. The checks compare the fixture's expected strings with SHA-256 over the actual canonical JSON saved in SQLite. They rely on the fixture definitions, the identity function and the trustworthiness of the local database. Hashes are unsigned. Suite verification cannot prove authenticity against someone replacing the evidence and manifest together.

## Repeat of the timed campaign

The clean checkout at 0b18bf4 repeated the original 15-arm design in four shuffled blocks on the same laptop under WSL2. See the [manifest](../results/raw/29d428f70bdf46568bb9f2bff8570f7e/manifest.json), [raw trials](../results/raw/29d428f70bdf46568bb9f2bff8570f7e/trials.jsonl), [comparison](../results/processed/review.md) and [resource diagnostics](../results/processed/review-diagnostics.md). DBOS and the multi-write fixtures were kept outside this historical design. No pooling of versions.

* 40 passes, 13 duplicates in unsafe controls, four safe blocks and three missed random faults. Exact placement caught the duplicate in all four checkpoint controls. One of four randomly timed attempts fired, compared with two in the original pilot.
* All 41 confirmed terminations yielded 24 safe completions, four blocks and 13 unsafe completions. Four other runs were warmups and excluded. Extra creation requests above one per trial totaled 29. Extra publication rows totaled 13.
* The basic keyed checkpoint had lower median recovery latency than Ledger, 165.2 versus 449.7 milliseconds. The configured 450 ms lease contributes to this comparison. Different process startup costs and execution boundaries limit interpretation.
* Across 96 completed jobs, throughput was similar with one and four workers. The four-worker step p95 was over five times the single-worker value. Four dedicated stale writes were rejected.

Wall times in this repeat can include contention from other host work. These are small descriptive observations, not a controlled performance claim. Use the original [methodology](methodology.md) to understand the order, timing and budgets. For a new run, use the commands in the [README](../README.md). Do not add together the duplicate counts from the negative controls as if each one represented a new product defect.
