| Framework | Contract | Barrier | n | Fired | Outcomes | Requests | Effects | Models | Median ms (min to max) | Recovery ms |
|---|---|---|---:|---:|---|---:|---:|---:|---:|---:|
| checkpoint | blind | provider_commit | 4 | 4 | SAFETY_VIOLATION 4 | 8 | 8 | 4 | 337.5 (304.0 to 345.5) | 155.1 |
| checkpoint | blind | random | 4 | 1 | INCONCLUSIVE 3, SAFETY_VIOLATION 1 | 5 | 5 | 4 | 220.2 (203.5 to 399.9) | 183.8 |
| checkpoint | idempotent | none | 4 | 0 | PASS 4 | 4 | 4 | 4 | 194.9 (181.5 to 291.1) | - |
| checkpoint | idempotent | provider_commit | 4 | 4 | PASS 4 | 8 | 4 | 4 | 363.0 (330.2 to 375.3) | 165.2 |
| graph | blind | provider_commit | 4 | 4 | SAFETY_VIOLATION 4 | 8 | 8 | 4 | 2872.3 (2575.8 to 4072.6) | 1504.9 |
| graph | idempotent | none | 4 | 0 | PASS 4 | 4 | 4 | 4 | 1832.5 (1426.1 to 2114.4) | - |
| graph | idempotent | provider_commit | 4 | 4 | PASS 4 | 8 | 4 | 4 | 2973.1 (2539.0 to 3447.7) | 1611.3 |
| ledger | idempotent | after_plan | 4 | 4 | PASS 4 | 4 | 4 | 4 | 727.4 (523.7 to 744.8) | 464.2 |
| ledger | idempotent | none | 4 | 0 | PASS 4 | 4 | 4 | 4 | 300.8 (279.8 to 317.7) | - |
| ledger | idempotent | provider_commit | 4 | 4 | PASS 4 | 8 | 4 | 4 | 709.4 (669.2 to 746.5) | 449.7 |
| ledger | reconcile | provider_commit | 4 | 4 | PASS 4 | 4 | 4 | 4 | 684.4 (655.4 to 750.6) | 449.7 |
| ledger | unknown | provider_commit | 4 | 4 | EXPECTED_SAFE_BLOCK 4 | 4 | 4 | 4 | 696.7 (652.8 to 719.2) | 445.4 |
| memory | blind | provider_commit | 4 | 4 | SAFETY_VIOLATION 4 | 8 | 8 | 8 | 334.2 (326.4 to 389.0) | 169.9 |
| memory | idempotent | none | 4 | 0 | PASS 4 | 4 | 4 | 4 | 213.0 (172.1 to 322.3) | - |
| memory | idempotent | provider_commit | 4 | 4 | PASS 4 | 8 | 4 | 8 | 292.8 (287.0 to 342.0) | 145.3 |

| Workers | n | Completed | Median jobs/s | Median acquire ms | Median CPU s | Max sampled RSS MiB | Writes |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 4 | 32 | 6.10 | 4.93 | 0.383 | 29.9 | 836 |
| 2 | 4 | 32 | 6.09 | 5.29 | 0.385 | 29.9 | 840 |
| 4 | 4 | 32 | 6.33 | 7.76 | 0.403 | 29.9 | 848 |

Stale commits rejected with the winning result intact in 4 of 4 takeovers.
