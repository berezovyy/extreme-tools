# xsort macOS Scoreboard

2026-12-15 · Apple M5 Pro · macOS 26.6.2 (APFS) · `xsort` 0.1.0 · warm OS cache, `hyperfine` median, output piped. 100% zero-cache (reads full input every run). Parity verified vs `gsort` (`†` = differs, `—` = unsupported). Raw JSON: `bench/results/raw/xsort.json` · Re-run: `python3 -I bench/bench_suite.py --tool xsort`.

> Tools: `xsort` (xsort 0.1.0), `gsort` (sort (GNU coreutils) 9.12), `uu-sort` (sort (uutils coreutils) 0.13.0), `sort` (macOS BSD)

| Scenario | `xsort` | `gsort` | `uu-sort` | `sort` | vs fastest rival |
|---|---:|---:|---:|---:|---:|
| 16 MB words — lexicographic sort | **7.5 ms** | 57.3 ms | 24.7 ms | 152 ms | **3.28×** vs `uu-sort` |
| 16 MB words — reverse sort (`-r`) | **7.4 ms** | 56.1 ms | 25.2 ms | 153 ms | **3.38×** vs `uu-sort` |
| 16 MB words — unique sort (`-u`) | **8.9 ms** | 57.7 ms | 32.7 ms | 161 ms | **3.67×** vs `uu-sort` |
| 16 MB words — case-fold (`-f`) | **8.0 ms** | 65.4 ms | 35.9 ms | 197 ms | **4.47×** vs `uu-sort` |
| 29 MB CSV — numeric key (`-t, -k3,3n`) | **10.1 ms** | 68.9 ms | 72.2 ms | 185 ms | **6.83×** vs `gsort` |
| 29 MB CSV — text key (`-t, -k2,2`) | **10.5 ms** | 64.5 ms | 79.4 ms | 132 ms | **6.17×** vs `gsort` |
| 28 MB presorted — check sorted (`-c`) | **2.6 ms** | 11.5 ms | 11.2 ms | 34.5 ms | **4.39×** vs `uu-sort` |
| 59 MB log — full lexicographic sort | **15.1 ms** | 74.5 ms | 51.9 ms | 298 ms | **3.43×** vs `uu-sort` |

**Summary**: `xsort` wins **8/8** scenarios vs the fastest parity-verified rival (geomean **4.29×**, range **3.28× – 6.8×**).
