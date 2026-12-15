# xgrep vs rawgrep Scoreboard (Linux ext4, same machine)

2026-12-15 · Apple M5 Pro, Linux x86_64 container under Rosetta · 15 cores · `xgrep` 0.1.0 · `rawgrep` `0.3.1` · warm OS cache, hyperfine median, output piped. 100% output parity verified against `rg` 14.1.1 (`†` if different). Raw JSON: `bench/results/raw/xgrep-vs-rawgrep-image.json`.

| Scenario | `xgrep` (0-cache) | `rawgrep --no-cache` | `xgrep` vs `rawgrep --no-cache` | `xgrep --fast` | `rawgrep` 0.3.1 | `--fast` vs `rawgrep` |
|---|---:|---:|---:|---:|---:|---:|
| Linux (97k files) — `TODO` | **103 ms** | 336 ms | **3.26× faster** | **54.9 ms** | 107 ms | **1.95× faster** |
| Linux (97k files) — regex `[A-Z]+_SUSPEND` | **114 ms** | 236 ms | **2.07× faster** | **58.0 ms** | 187 ms | **3.23× faster** |
| Linux (97k files) — ignore case `-i pm_resume` | **106 ms** | 183 ms | **1.73× faster** | **47.4 ms** | 236 ms | **4.97× faster** |
| Linux (97k files) — no match | **93.5 ms** | 334 ms | **3.57× faster** | **36.0 ms** | 62.0 ms | **1.72× faster** |
| Chromium (486k files, 8.9 GB) — `TODO(crbug...)` | **309 ms** | 501 ms | **1.62× faster** | **77.2 ms** | 202 ms | **2.62× faster** |
| Chromium (486k files) — unseen query (0 cache) | **301 ms** | 1,538 ms | **5.11× faster** | **75.4 ms** | 1,488 ms | **19.74× faster** |
| 1.5 GB file — `-c "Sherlock Holmes"` | **70.1 ms** | 1,247 ms | **17.80× faster** | **66.1 ms** | 1,358 ms | **20.55× faster** |
| 1.5 GB file — 5-way alternation `-c` | **105 ms** | 329 ms | **3.15× faster** | **95.9 ms** | 330 ms | **3.44× faster** |

> Both tools ran in the same Linux container with root access. The filesystem is a mounted image file, the only case where `xgrep` reads the image directly. For ordinary disks, see [xgrep-vs-rawgrep.md](xgrep-vs-rawgrep.md). Plain `xgrep` uses no cache. `xgrep --fast` uses its index, which needs no root access. `rawgrep` uses its on-disk cache unless `--no-cache` is given.
