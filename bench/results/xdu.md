# xdu macOS Scoreboard

2026-12-15 · Apple M5 Pro · macOS 26.6.2 (APFS) · `xdu` 0.1.0 · warm OS cache, `hyperfine` median, output piped. `xdu (zero-cache)` passes `--no-cache` (pure zero-cache, apples-to-apples vs rivals); `xdu (snap)` uses the live-verified macOS FSEvents snapshot. Parity verified vs `du` (`†` = differs, `—` = unsupported). Raw JSON: `bench/results/raw/xdu.json` · Re-run: `python3 -I bench/bench_suite.py --tool xdu`.

> Tools: `xdu` (xdu 0.1.0), `dua` (dua 3.1.1), `dust` (Dust 1.2.8), `gdu-go` (Version: v6.0.0), `bdu` (bdu 0.1.1), `du` (macOS BSD)

| Scenario | `xdu (zero-cache)` | `xdu (snap)` | `dua` | `dust` | `gdu-go` | `bdu` | `du` | zero-cache vs fastest rival |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Linux (97k files) — allocated summary | 40.4 ms | **10.0 ms** | 69.8 ms | 108 ms | 76.9 ms | 66.1 ms | 178 ms | **1.64×** vs `bdu` |
| Linux (97k files) — apparent size summary | 40.4 ms | **10.1 ms** | 69.5 ms | 107 ms | 76.5 ms | 66.1 ms | — | **1.64×** vs `bdu` |
| Linux (97k files) — directory tree depth 2 | 41.2 ms | **11.0 ms** | — | 115 ms | 77.4 ms | 68.2 ms | 180 ms | **1.66×** vs `bdu` |
| Linux (97k files) — single-threaded `-j 1` | 153 ms | **10.2 ms** | — | — | — | 153 ms | 178 ms | **1.00×** vs `bdu` |
| Repo (3k files) — allocated summary | **2.5 ms** | 2.5 ms | 5.7 ms | 6.5 ms | 9.3 ms | 4.9 ms | 5.6 ms | **1.99×** vs `bdu` |
| Monorepo (500k files, 8.9 GB) — allocated summary | 562 ms | **13.3 ms** | 638 ms | 1,435 ms | 606 ms | 589 ms | 1,181 ms | **1.05×** vs `bdu` |

**Summary**: `xdu (zero-cache)` wins **6/6** zero-cache scenarios vs the fastest rival (geomean **1.45×**, range **1.00× – 1.99×**); `xdu (snap)` wins **6/6** (geomean **8.41×**, range **1.99× – 44.2×**).
