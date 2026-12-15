# xgrep vs rawgrep Scoreboard (Linux ext4, same machine)

2026-12-15 · Apple M5 Pro, Linux x86_64 container under Rosetta · 15 cores · `xgrep` 0.1.0 · `rawgrep` `0.3.1` · warm OS cache, hyperfine median, output piped. 100% output parity verified against `rg` 14.1.1 (`†` if different). Raw JSON: `bench/results/raw/xgrep-vs-rawgrep.json`.

| Scenario | `xgrep` (0-cache) | `rawgrep --no-cache` | `xgrep` vs `rawgrep --no-cache` | `xgrep --fast` | `rawgrep` 0.3.1 | `--fast` vs `rawgrep` |
|---|---:|---:|---:|---:|---:|---:|
| 1.5 GB file — `-c "Sherlock Holmes"` | **64.4 ms** | 1,408 ms | **21.87× faster** | **63.0 ms** | 1,532 ms | **24.31× faster** |
| 1.5 GB file — 5-way alternation `-c` | **105 ms** | 551 ms | **5.23× faster** | **102 ms** | 336 ms | **3.30× faster** |

> Both tools ran in the same Linux container with root access. The filesystem behaves like a partition on a real disk. Here `xgrep` reads files normally. Plain `xgrep` uses no cache. `xgrep --fast` uses its index, which needs no root access. `rawgrep` uses its on-disk cache unless `--no-cache` is given.
