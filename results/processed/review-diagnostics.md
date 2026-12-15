# Pilot diagnostics

Of 60 measured cases, 41 triggered process termination. Among those, 37 reached completed status and 24 both completed and passed the safety oracle.

Extra creation requests above one per case numbered 29. Extra physical effects numbered 13. Cases ending blocked numbered 4.

| Workers | Steps | Median ms | p95 ms | Transactions | Payload bytes/step | Median final DB bytes |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 320 | 9.08 | 22.19 | 900 | 752.2 | 200704 |
| 2 | 320 | 9.72 | 60.28 | 904 | 752.2 | 200704 |
| 4 | 320 | 11.46 | 116.42 | 912 | 752.3 | 200704 |

Each step duration starts after durable admission and ends after result commit. Each batch uses a new database. Event payload size excludes indexes and row overhead. Transactions count committed workflow transactions during batch execution, including reads and empty polls. Provider transactions are separate. Timings within a workflow are correlated.
