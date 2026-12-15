# xgrep vs rawgrep Scoreboard (Linux ext4, same machine)

2026-12-15 · Apple M5 Pro, Linux x86_64 container under Rosetta · 15 cores · `xgrep` 0.1.0 · `rawgrep` `0.3.1` · warm OS cache, hyperfine median, output piped. 100% output parity verified against `rg` 14.1.1 (`†` if different). Raw JSON: `bench/results/raw/xgrep-vs-rawgrep-image.json`.

| Scenario | `xgrep` (0-cache) | `rawgrep --no-cache` | `xgrep` vs `rawgrep --no-cache` | `xgrep --fast` | `rawgrep` 0.3.1 | `--fast` vs `rawgrep` |
|---|---:|---:|---:|---:|---:|---:|
| 1.5 GB file — `-c "Sherlock Holmes"` | **70.1 ms** | 1,247 ms | **17.80× faster** | **66.1 ms** | 1,358 ms | **20.55× faster** |
| 1.5 GB file — 5-way alternation `-c` | **105 ms** | 329 ms | **3.15× faster** | **95.9 ms** | 330 ms | **3.44× faster** |

> Both tools ran in the same Linux container with root access. The filesystem is a mounted image file, the only case where `xgrep` reads the image directly. For ordinary disks, see [xgrep-vs-rawgrep.md](xgrep-vs-rawgrep.md). Plain `xgrep` uses no cache. `xgrep --fast` uses its index, which needs no root access. `rawgrep` uses its on-disk cache unless `--no-cache` is given.
