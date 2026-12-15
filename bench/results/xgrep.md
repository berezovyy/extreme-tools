# xgrep macOS Scoreboard

2026-12-15 · Apple M5 Pro · macOS 26.6.2 (APFS) · `xgrep` 0.1.0 · warm OS cache, hyperfine median, output piped. 100% output parity verified against `rg` (`†` if different). Raw JSON: `bench/results/raw/xgrep.json` · Re-run: `python3 -I bench/bench_xgrep.py`.

| Scenario | `xgrep` | `xgrep --fast` | `rg` | `bgrep` | `grep` (macOS) | vs fastest rival |
|---|---:|---:|---:|---:|---:|---:|
| Linux kernel (97k files) — `TODO` | 182 ms | **24.0 ms** | 1,217 ms | 1,216 ms | 8,336 ms | **50.7×** vs `bgrep` |
| Linux kernel (97k files) — regex `[A-Z]+_SUSPEND` | 119 ms | **18.9 ms** | 1,201 ms | 1,217 ms | 21.9 s | **63.4×** vs `rg` |
| Linux kernel (97k files) — ignore case `-i pm_resume` | 120 ms | **10.9 ms** | 1,207 ms | 1,217 ms | 23.8 s | **110.3×** vs `rg` |
| 1.5 GB file — `-c "Sherlock Holmes"` | 20.0 ms | **20.0 ms** | 122 ms | 49.6 ms | 5,565 ms | **2.5×** vs `bgrep` |
| 1.5 GB file — 5-way alternation `-c` | **23.5 ms** | 23.6 ms | 224 ms | 68.6 ms | 35.2 s | **2.9×** vs `bgrep` |
| 650 MB Ukrainian — `-ci "шерлок холмс"` | **13.2 ms** | 13.3 ms | 104 ms | 100 ms | 7,469 ms | **7.6×** vs `bgrep` |
