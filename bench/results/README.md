# Benchmark results

Updated 2026-12-15 · Apple M5 Pro · macOS 26.6.2 (APFS).

Reproduce any scoreboard:
- `xgrep` (macOS): `python3 -I bench/bench_xgrep.py` → [xgrep.md](xgrep.md)
- `xgrep` vs `rawgrep` (Linux ext4): `sh bench/run_rawgrep_linux.sh` → [xgrep-vs-rawgrep.md](xgrep-vs-rawgrep.md)
- All 9 companion tools (macOS): `python3 -I bench/bench_suite.py` (or `--tool <name>`)

| Tool | Scoreboard | Competitors | Wins vs fastest rival | Geomean speedup |
|---|---|---|---:|---:|
| `xgrep` (macOS) | [xgrep.md](xgrep.md) | `rg`, `bgrep`, `grep` (macOS) | see table | see table |
| `xgrep` (Linux, no cache) | [xgrep-vs-rawgrep.md](xgrep-vs-rawgrep.md) | `rawgrep --no-cache` | **2/2** | **10.69×** |
| `xgrep --fast` (Linux) | [xgrep-vs-rawgrep.md](xgrep-vs-rawgrep.md) | `rawgrep` | **2/2** | **8.96×** |
| `xgrep` (Linux disk image, no cache) | [xgrep-vs-rawgrep-image.md](xgrep-vs-rawgrep-image.md) | `rawgrep --no-cache` | **2/2** | **7.49×** |
| `xfd` | [xfd.md](xfd.md) | `fd`, `bfs`, `bfd`, `find` | **7/7** | **1.56×** |
| `xdu` | [xdu.md](xdu.md) | `dua`, `dust`, `gdu-go`, `bdu`, `du` | **5/5** | **1.55×** |
| `xjq` | [xjq.md](xjq.md) | `jaq`, `gojq`, `jq`, `bjq` | **8/8** | **17.31×** |
| `xawk` | [xawk.md](xawk.md) | `mawk`, `gawk`, `bawk`, `awk` | **8/8** | **4.97×** |
| `xloc` | [xloc.md](xloc.md) | `tokei`, `scc`, `cloc` | **5/5** | **5.69×** |
| `xsed` | [xsed.md](xsed.md) | `sd`, `gsed`, `sed` | **8/8** | **15.71×** |
| `xsort` | [xsort.md](xsort.md) | `gsort`, `uu-sort`, `sort` | **8/8** | **4.29×** |
| `xcsv` | [xcsv.md](xcsv.md) | `qsv`, `xan`, `mlr`, `csvtk` | **7/7** | **8.38×** |
| `xyq` | [xyq.md](xyq.md) | `yq`, `dasel` | **7/7** | **33.54×** |
