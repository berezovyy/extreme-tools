# xjq macOS Scoreboard

2026-12-15 · Apple M5 Pro · macOS 26.6.2 (APFS) · `xjq` 0.1.0 · warm OS cache, `hyperfine` median, output piped. 100% zero-cache (reads full input every run). Parity verified vs `jq` (`†` = differs, `—` = unsupported). Raw JSON: `bench/results/raw/xjq.json` · Re-run: `python3 -I bench/bench_suite.py --tool xjq`.

> Tools: `xjq` (xjq 0.1.0), `jaq` (jaq 3.2.0), `gojq` (gojq 0.12.20 (rev: e7c14ec/go1.27.3)), `jq` (jq-1.8.2), `bjq` (bjq 0.1.1)

| Scenario | `xjq` | `jaq` | `gojq` | `jq` | `bjq` | vs fastest rival |
|---|---:|---:|---:|---:|---:|---:|
| 21 MB NDJSON (150k) — `-r .user.name` | **2.7 ms** | 226 ms | 441 ms | 244 ms | 16.2 ms | **5.95×** vs `bjq` |
| 21 MB NDJSON — filter + project `select(.status>=400)` | **3.5 ms** | 296 ms | 445 ms | 348 ms | 20.9 ms | **6.01×** vs `bjq` |
| 21 MB NDJSON — compact reformat `-c .` | **5.7 ms** | 308 ms | 512 ms | 592 ms | 22.2 ms | **3.92×** vs `bjq` |
| 21 MB NDJSON — slurp `group_by(.status)` | **2.5 ms** | 213 ms | 386 ms | 454 ms | 372 ms | **85.71×** vs `jaq` |
| 21 MB NDJSON — regex `test("^/api/v2/")` | **3.2 ms** | 465 ms | 488 ms | 384 ms | 1,424 ms | **121.71×** vs `jq` |
| 21 MB NDJSON — update `.ms |= . * 2` | **5.5 ms** | 336 ms | 726 ms | 836 ms | 111 ms | **20.14×** vs `bjq` |
| 21 MB NDJSON — format `@csv` | **3.9 ms** | 350 ms | 513 ms | 388 ms | 97.3 ms | **24.76×** vs `bjq` |
| 106 MB NDJSON (750k) — filter + project | **8.8 ms** | 1,480 ms | 2,242 ms | 1,654 ms | 97.0 ms | **11.07×** vs `bjq` |

**Summary**: `xjq` wins **8/8** scenarios vs the fastest parity-verified rival (geomean **17.31×**, range **3.92× – 121.7×**).
