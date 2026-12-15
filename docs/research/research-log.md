# Research and environment log

2026-12-15. See literature-review.md and ecosystem-comparison.md for overlap and ADRs for the system model and SQLite sources. Windows host Ryzen 7 260, 16 logical CPUs, uv 0.12.7, default Python 3.14.2. Selected installed Python 3.12.11 with SQLite 3.49.1. WSL2 kernel 6.6.87.2, Python 3.12.3 and SQLite 3.45.1 in the working distribution. Default Ubuntu VHD missing. Docker CLI absent. Use isolated Linux scratch space and native Windows tests. Standard library runtime with strict JSON, locked optional dependencies. No GPU or cloud calls required.
