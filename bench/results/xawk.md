# xawk macOS Scoreboard

2026-12-15 · Apple M5 Pro · macOS 26.6.2 (APFS) · `xawk` 0.1.0 · warm OS cache, `hyperfine` median, output piped. 100% zero-cache (reads full input every run). Parity verified vs `awk` (`†` = differs, `—` = unsupported). Raw JSON: `bench/results/raw/xawk.json` · Re-run: `python3 -I bench/bench_suite.py --tool xawk`.

> Tools: `xawk` (xawk 0.1.0), `mawk` (mawk 1.3.4 20260302), `gawk` (GNU Awk 5.4.2, API 4.1, PMA Avon 8-g1, (GNU MPFR), `bawk` (bawk 0.1.1), `awk` (macOS BSD)

| Scenario | `xawk` | `mawk` | `gawk` | `bawk` | `awk` | vs fastest rival |
|---|---:|---:|---:|---:|---:|---:|
| 29 MB CSV — sum column 3 (`-F,`) | **2.5 ms** | 72.6 ms | 77.1 ms | 13.7 ms | 510 ms | **5.38×** vs `bawk` |
| 59 MB log — print field 1 (`{ print $1 }`) | **6.1 ms** | 105 ms | 113 ms | 16.0 ms | 886 ms | **2.63×** vs `bawk` |
| 59 MB log — count by key (`c[$3]++`) | **3.9 ms** | 77.6 ms | 85.9 ms | 14.4 ms | 846 ms | **3.73×** vs `bawk` |
| 59 MB log — regex filter (`/ERROR|WARN/`) | **6.5 ms** | 44.1 ms | 107 ms | 31.8 ms | 980 ms | **4.92×** vs `bawk` |
| 59 MB log — `gsub(/http/, "https")` | **11.8 ms** | 112 ms | 484 ms | 39.4 ms | 1,383 ms | **3.34×** vs `bawk` |
| 22 MB TSV — project `$1, $4, $2` | **4.9 ms** | 116 ms | 204 ms | 31.9 ms | 483 ms | **6.53×** vs `bawk` |
| 29 MB CSV — `printf "%s:%.1f\n", $2, $3` | **4.9 ms** | 187 ms | 242 ms | 95.2 ms | 709 ms | **19.31×** vs `bawk` |
| 59 MB log — count records (`END { print NR }`) | **2.9 ms** | 11.0 ms | 37.0 ms | 9.7 ms | 841 ms | **3.38×** vs `bawk` |

**Summary**: `xawk` wins **8/8** scenarios vs the fastest parity-verified rival (geomean **4.97×**, range **2.63× – 19.3×**).
