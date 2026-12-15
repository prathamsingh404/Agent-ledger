| Framework | Contract | Barrier | n | Fired | Outcomes | Requests | Effects | Models | Median ms (min to max) | Recovery ms |
|---|---|---|---:|---:|---|---:|---:|---:|---:|---:|
| checkpoint | blind | provider_commit | 4 | 4 | SAFETY_VIOLATION 4 | 8 | 8 | 4 | 365.7 (337.2 to 390.9) | 169.8 |
| checkpoint | blind | random | 4 | 2 | INCONCLUSIVE 2, SAFETY_VIOLATION 2 | 6 | 6 | 4 | 292.6 (203.5 to 406.4) | 184.3 |
| checkpoint | idempotent | none | 4 | 0 | PASS 4 | 4 | 4 | 4 | 243.7 (218.6 to 267.0) | - |
| checkpoint | idempotent | provider_commit | 4 | 4 | PASS 4 | 8 | 4 | 4 | 354.5 (340.6 to 396.2) | 169.7 |
| graph | blind | provider_commit | 4 | 4 | SAFETY_VIOLATION 4 | 8 | 8 | 4 | 3204.8 (2934.0 to 3446.4) | 1798.3 |
| graph | idempotent | none | 4 | 0 | PASS 4 | 4 | 4 | 4 | 1750.0 (1628.4 to 1830.3) | - |
| graph | idempotent | provider_commit | 4 | 4 | PASS 4 | 8 | 4 | 4 | 2997.4 (2822.0 to 3352.9) | 1619.6 |
| ledger | idempotent | after_plan | 4 | 4 | PASS 4 | 4 | 4 | 4 | 729.7 (703.9 to 741.2) | 477.3 |
| ledger | idempotent | none | 4 | 0 | PASS 4 | 4 | 4 | 4 | 321.5 (299.7 to 345.0) | - |
| ledger | idempotent | provider_commit | 4 | 4 | PASS 4 | 8 | 4 | 4 | 713.8 (701.1 to 838.3) | 453.4 |
| ledger | reconcile | provider_commit | 4 | 4 | PASS 4 | 4 | 4 | 4 | 707.6 (699.8 to 717.1) | 450.0 |
| ledger | unknown | provider_commit | 4 | 4 | EXPECTED_SAFE_BLOCK 4 | 4 | 4 | 4 | 705.6 (684.8 to 749.4) | 438.6 |
| memory | blind | provider_commit | 4 | 4 | SAFETY_VIOLATION 4 | 8 | 8 | 8 | 350.6 (339.0 to 397.4) | 181.7 |
| memory | idempotent | none | 4 | 0 | PASS 4 | 4 | 4 | 4 | 216.2 (190.6 to 245.3) | - |
| memory | idempotent | provider_commit | 4 | 4 | PASS 4 | 8 | 4 | 8 | 369.1 (349.1 to 389.1) | 191.8 |

| Workers | n | Completed | Median jobs/s | Median acquire ms | Median CPU s | Max sampled RSS MiB | Writes |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 4 | 32 | 5.14 | 6.31 | 0.436 | 28.9 | 836 |
| 2 | 4 | 32 | 5.19 | 6.21 | 0.440 | 28.9 | 840 |
| 4 | 4 | 32 | 5.27 | 10.41 | 0.458 | 28.9 | 848 |

Stale commits rejected with the winning result intact in 4 of 4 takeovers.
