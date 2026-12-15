# xfd macOS Scoreboard

2026-12-15 · Apple M5 Pro · macOS 26.6.2 (APFS) · `xfd` 0.1.0 · warm OS cache, `hyperfine` median, output piped. `xfd (zero-cache)` passes `--no-cache` (pure zero-cache, apples-to-apples vs rivals); `xfd (snap)` uses the live-verified macOS FSEvents snapshot. Parity verified vs `fd` (`†` = differs, `—` = unsupported). Raw JSON: `bench/results/raw/xfd.json` · Re-run: `python3 -I bench/bench_suite.py --tool xfd`.

> Tools: `xfd` (xfd 0.1.0), `fd` (fd 10.5.2), `bfs` (bfs 4.1.7), `bfd` (bfd 0.1.2), `find` (macOS BSD)

| Scenario | `xfd (zero-cache)` | `xfd (snap)` | `fd` | `bfs` | `bfd` | `find` | zero-cache vs fastest rival |
|---|---:|---:|---:|---:|---:|---:|---:|
| Linux (97k files) — all entries (`-H -I`) | 39.5 ms | **4.8 ms** | 65.5 ms | 66.7 ms | 65.6 ms | 297 ms | **1.66×** vs `fd` |
| Linux (97k files) — `*.c` extension (`-H -I -e c`) | 39.4 ms | **4.3 ms** | 65.4 ms | 68.3 ms | 65.4 ms | 310 ms | **1.66×** vs `bfd` |
| Linux (97k files) — symlinks (`-H -I -t l`) | 39.3 ms | **4.1 ms** | 65.4 ms | 66.3 ms | 65.4 ms | 310 ms | **1.66×** vs `fd` |
| Linux (97k files) — max depth 3 (`-H -I -d 3`) | 8.3 ms | **4.0 ms** | 14.0 ms | 11.6 ms | 9.7 ms | 42.5 ms | **1.16×** vs `bfd` |
| Linux (97k files) — default traversal | 41.9 ms | **6.8 ms** | 72.4 ms | — | 68.6 ms | — | **1.64×** vs `bfd` |
| Linux (97k files) — regex `[0-9]\.c$` (default exclusions) | 40.2 ms | **5.1 ms** | 72.4 ms | — | 68.9 ms | — | **1.71×** vs `bfd` |
| Repo (3k files) — files `>10k` (`-H -I`) | **3.6 ms** | 3.6 ms | 11.1 ms | 6.3 ms | 5.5 ms | 10.4 ms | **1.55×** vs `bfd` |

**Summary**: `xfd (zero-cache)` wins **7/7** zero-cache scenarios vs the fastest rival (geomean **1.56×**, range **1.16× – 1.71×**); `xfd (snap)` wins **7/7** (geomean **7.73×**, range **1.53× – 16.1×**).
