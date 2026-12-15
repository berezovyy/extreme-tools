# xgrep vs rawgrep Scoreboard (Linux ext4, same machine)

2026-12-15 · Apple M5 Pro, Linux x86_64 container under Rosetta · 15 cores · `xgrep` 0.1.0 · `rawgrep` `0.3.1` · warm OS cache, hyperfine median, output piped. 100% output parity verified against `rg` 14.1.1 (`†` if different). Raw JSON: `bench/results/raw/xgrep-vs-rawgrep.json`.

| Scenario | `xgrep` (0-cache) | `rawgrep --no-cache` | `xgrep` vs `rawgrep --no-cache` | `xgrep --fast` | `rawgrep` 0.3.1 | `--fast` vs `rawgrep` |
|---|---:|---:|---:|---:|---:|---:|
| Linux (97k files) — `TODO` | **131 ms** | 341 ms | **2.60× faster** | **54.1 ms** | 105 ms | **1.94× faster** |
| Linux (97k files) — regex `[A-Z]+_SUSPEND` | **136 ms** | 233 ms | **1.71× faster** | **59.2 ms** | 186 ms | **3.14× faster** |
| Linux (97k files) — ignore case `-i pm_resume` | **135 ms** | 180 ms | **1.34× faster** | **45.8 ms** | 235 ms | **5.13× faster** |
| Linux (97k files) — no match | **122 ms** | 329 ms | **2.70× faster** | **34.7 ms** | 62.7 ms | **1.81× faster** |
| Chromium (486k files, 8.9 GB) — `TODO(crbug...)` | 2,581 ms | **2,269 ms** | 1.14× slower | **79.8 ms** | 205 ms | **2.57× faster** |
| Chromium (486k files) — unseen query (0 cache) | 3,966 ms | **2,252 ms** | 1.76× slower | **75.4 ms** | 2,267 ms | **30.08× faster** |
| 1.5 GB file — `-c "Sherlock Holmes"` | **64.4 ms** | 1,408 ms | **21.87× faster** | **63.0 ms** | 1,532 ms | **24.31× faster** |
| 1.5 GB file — 5-way alternation `-c` | **105 ms** | 551 ms | **5.23× faster** | **102 ms** | 336 ms | **3.30× faster** |

> Both tools ran in the same Linux container with root access. The filesystem behaves like a partition on a real disk. Here `xgrep` reads files normally. Plain `xgrep` uses no cache. `xgrep --fast` uses its index, which needs no root access. `rawgrep` uses its on-disk cache unless `--no-cache` is given.
