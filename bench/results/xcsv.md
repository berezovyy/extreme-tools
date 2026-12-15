# xcsv macOS Scoreboard

2026-12-15 · Apple M5 Pro · macOS 26.6.2 (APFS) · `xcsv` 0.1.0 · warm OS cache, `hyperfine` median, output piped. 100% zero-cache (reads full input every run). Parity verified vs `qsv` (`†` = differs, `—` = unsupported). Raw JSON: `bench/results/raw/xcsv.json` · Re-run: `python3 -I bench/bench_suite.py --tool xcsv`.

> Tools: `xcsv` (xcsv 0.1.0), `qsv` (qsv 30.0.0-jemalloc-apply;fetch;foreach;geocode;), `xan` (0.61.0), `mlr` (mlr 6.24.0), `csvtk` (csvtk v0.39.0)

| Scenario | `xcsv` | `qsv` | `xan` | `mlr` | `csvtk` | vs fastest rival |
|---|---:|---:|---:|---:|---:|---:|
| 29 MB plain CSV (700k) — row count | **2.0 ms** | 23.6 ms | 13.1 ms | 93.5 ms | 181 ms | **6.62×** vs `xan` |
| 28 MB quoted CSV (380k) — row count | **2.0 ms** | 23.3 ms | 19.7 ms | 65.9 ms | 121 ms | **9.90×** vs `xan` |
| 29 MB plain CSV — select 3 columns | **4.5 ms** | 45.5 ms | 25.4 ms | 137 ms | 184 ms | **5.66×** vs `xan` |
| 28 MB quoted CSV — select 4 named cols | **6.0 ms** | 49.0 ms | 34.5 ms | 90.2 ms | 116 ms | **5.78×** vs `xan` |
| 28 MB quoted CSV — regex search `urgent|refund` | **4.0 ms** | 39.7 ms | 36.2 ms | 201 ms | 232 ms | **9.11×** vs `xan` |
| 28 MB quoted CSV — full column `stats` | **4.7 ms** | 67.8 ms | 125 ms | — | — | **14.38×** vs `qsv` |
| 28 MB quoted CSV — `frequency` on `city` | **3.2 ms** | 35.0 ms | 32.7 ms | 66.5 ms | 115 ms | **10.36×** vs `xan` |

**Summary**: `xcsv` wins **7/7** scenarios vs the fastest parity-verified rival (geomean **8.38×**, range **5.66× – 14.4×**).
