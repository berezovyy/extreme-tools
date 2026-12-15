# xloc macOS Scoreboard

2026-12-15 · Apple M5 Pro · macOS 26.6.2 (APFS) · `xloc` 0.1.0 · warm OS cache, `hyperfine` median, output piped. `xloc (zero-cache)` passes `--no-cache` (pure zero-cache, apples-to-apples vs rivals); `xloc (snap)` uses the live-verified macOS FSEvents snapshot. Parity verified vs `tokei` (`†` = differs, `—` = unsupported). Raw JSON: `bench/results/raw/xloc.json` · Re-run: `python3 -I bench/bench_suite.py --tool xloc`.

> Tools: `xloc` (xloc 0.1.0), `tokei` (tokei 15.0.0 compiled with serialization support), `scc` (scc version 4.1.0), `cloc` (2.12)

| Scenario | `xloc (zero-cache)` | `xloc (snap)` | `tokei` | `scc` | `cloc` | zero-cache vs fastest rival |
|---|---:|---:|---:|---:|---:|---:|
| Linux (97k files) — default count | 204 ms | **14.3 ms** | 1,394 ms | 1,221 ms | 21.2 s | **5.99×** vs `scc` |
| Linux (97k files) — JSON output | 204 ms | **13.6 ms** | 1,415 ms | 1,252 ms | 21.2 s | **6.14×** vs `scc` |
| Linux (97k files) — `--no-ignore` (all files) | 199 ms | **199 ms** | 1,348 ms | 1,216 ms | 21.2 s | **6.11×** vs `scc` |
| Linux (97k files) — C / C Header only | 155 ms | **12.2 ms** | 1,057 ms | 852 ms | 21.2 s | **5.51×** vs `scc` |
| Repo (3k files) — default count | **5.1 ms** | 7.9 ms | 29.2 ms | 24.4 ms | 1,214 ms | **4.80×** vs `scc` |
| Monorepo (500k files, 8.9 GB) — default count | 7,370 ms | **22.5 ms** | 10.3 s | 7,903 ms | — | **1.07×** vs `scc` |

**Summary**: `xloc (zero-cache)` wins **6/6** zero-cache scenarios vs the fastest rival (geomean **4.31×**, range **1.07× – 6.14×**); `xloc (snap)` wins **6/6** (geomean **39.14×**, range **3.07× – 351.3×**).
