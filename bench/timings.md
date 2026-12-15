# Benchmark timings

[xgrep](#xgrep) · [rawgrep](#linux-vs-rawgrep) · [xfd](#xfd) · [xdu](#xdu) · [xjq](#xjq) · [xawk](#xawk) · [xloc](#xloc) · [xsed](#xsed) · [xsort](#xsort) · [xcsv](#xcsv) · [xyq](#xyq) · [Blood](#blood)

[How we measured](#how-we-measured) · [Run the benchmarks](README.md)

## xgrep

| Scenario | `xgrep` | `xgrep --fast` | `bgrep` | `rg` | `ugrep` | macOS `grep` |
|---|---:|---:|---:|---:|---:|---:|
| Linux kernel (97k files) · `TODO` | 118 ms | **30.8 ms** | 1,232 ms | 1,174 ms | 1,041 ms | 8,605 ms |
| Linux kernel (97k files) · `[A-Z]+_SUSPEND` | 118 ms | **25.5 ms** | 1,235 ms | 1,170 ms | 1,050 ms | 22,000 ms |
| Linux kernel (97k files) · `-i pm_resume` | 120 ms | **11.9 ms** | 1,236 ms | 1,179 ms | 1,040 ms | 24,400 ms |
| 1.5 GB file · `-c "Sherlock Holmes"` | **14.2 ms** | 14.4 ms | 38.2 ms | 111 ms | 99.4 ms | 5,408 ms |
| 1.5 GB file · five-way alternation `-c` | 18.7 ms | **18.6 ms** | 55.3 ms | 213 ms | 192 ms | 44,000 ms |
| 650 MB Ukrainian · `-ci "шерлок холмс"` | **11.2 ms** | 11.5 ms | 97.3 ms | 95.6 ms | 788 ms | 6,234 ms |

Plain `xgrep` uses no index. `--fast` uses a live index built before timing.

[`rg` 16.0.0 and `ugrep` 7.8.5](results/raw/xgrep-rivals.json) were measured on December 15 with eight timed runs per search. The other columns use the December 14 run with `bgrep` 0.1.7. macOS `grep` searches over 15 seconds were timed once.

### Repository searches

† [Timings and peak memory](README.md#file-discovery)

| Search | `xgrep` | `xgrep --fast` | `bgrep` | `rg` |
|---|---:|---:|---:|---:|
| `--files` · rust-analyzer † | **2.80 ms** | — | 4.72 ms | 8.41 ms |
| `--files` · Linux † | **53.04 ms** | — | 71.55 ms | 75.77 ms |
| Literal `'fn '` | 8.03 ms | **6.88 ms** | 24.33 ms | 28.00 ms |
| Files with matches (`-l fn`) | 5.86 ms | **5.84 ms** | 23.77 ms | 40.15 ms |
| Count matches (`-c fn`) | 6.12 ms | **6.08 ms** | 23.92 ms | 40.18 ms |
| Three alternatives | **7.06 ms** | 7.26 ms | 24.21 ms | 28.04 ms |
| 40 compressed files (`.zst`) | 3.35 ms | **3.33 ms** | 8.97 ms | 20.82 ms |
| Lookbehind (`-P`) | **7.42 ms** | 7.47 ms | 24.48 ms | 30.00 ms |
| Lookahead (`-P`) | **12.12 ms** | 12.35 ms | 32.43 ms | 32.57 ms |
| Backreference (`-P`) | 17.84 ms | **17.79 ms** | 33.69 ms | 39.45 ms |

### Separate rust-analyzer run with macOS grep

We ran [Blood’s search tests](https://blood-lang.org/bgrep) on 2,360 visible files in rust-analyzer. The compressed test uses its 40 largest Rust files.

| Search | `xgrep` | `xgrep --fast` | `bgrep` | `rg` | macOS `grep` |
|---|---:|---:|---:|---:|---:|
| Literal `fn ` | **11.59 ms** | 13.96 ms | 25.16 ms | 29.52 ms | 130 ms |
| Matching files · `-l fn` | **10.39 ms** | 10.62 ms | 24.38 ms | 39.91 ms | 65.14 ms |
| Count per file · `-c fn` | 10.79 ms | **10.46 ms** | 24.15 ms | 40.13 ms | 133 ms |
| `fn`, `struct` or `enum` | **11.91 ms** | 14.43 ms | 25.29 ms | 28.87 ms | 361 ms |
| List files · `--files` | 5.44 ms | **5.36 ms** | 5.57 ms | 8.46 ms | — |
| Search 40 Zstandard files | 4.98 ms | **4.94 ms** | 9.73 ms | 21.55 ms | — |
| Lookbehind | **11.38 ms** | 11.55 ms | 25.04 ms | 30.28 ms | — |
| Lookahead | 10.57 ms | **10.33 ms** | 24.11 ms | 29.30 ms | — |
| Backreference | **10.75 ms** | 10.98 ms | 24.90 ms | 32.40 ms | — |

### 1 GiB PCRE2 search

This separate test counts lines matching `(\w+)\s+\1\b` in the first GiB of Linux kernel C and header files. All nine runs returned **94,655**. Plain `xgrep` was **184×** faster than `bgrep`. This test is separate from the standard suite.

| Tool | Run 1 | Run 2 | Run 3 |
|---|---:|---:|---:|
| xgrep 0.1.0 | 36.803 ms | 37.102 ms | 36.600 ms |
| ripgrep 16.0.0 | 33,099.525 ms | 32,711.383 ms | 32,849.473 ms |
| bgrep 0.1.7 | 6,758.685 ms | 6,762.468 ms | 6,729.492 ms |

Input SHA-256: `a671dedec0a34e5b49e699713b5436949e16d35ff46c9f7d82e67b2aa33b3afd`.

Each tool ran once in each position with the OS cache warm and output piped. Run `./bench/run.sh --tool xgrep` to rebuild and verify this sample, then repeat the query with all three tools. The [runner](README.md) uses seven timed runs per tool by default.

## Linux vs rawgrep

[1.5 GB text file on Linux ext4](results/xgrep-vs-rawgrep.md) · median milliseconds

| Search | `xgrep` | `xgrep --fast` | `rawgrep --no-cache` | `rawgrep` |
|---|---:|---:|---:|---:|
| `-c "Sherlock Holmes"` | 64.4 | **63.0** | 1,408 | 1,532 |
| Five-way alternation `-c` | 105 | **102** | 551 | 336 |

### Features missing from rawgrep 0.3.1

| Task | xgrep options |
|---|---|
| Show surrounding lines | `-A`, `-B`, `-C` |
| Filter files | `--glob`, `--type`, `--max-filesize` |
| Export structured matches | `--json`, `--vimgrep`, `--column` |
| Match across lines or use lookarounds | `--multiline`, `--pcre2` |
| Follow symlinks or sort results | `--follow`, `--sort` |
| Search compressed or encoded files | `--search-zip`, `--encoding` |

Both `xgrep` modes run without root on macOS and Linux. [rawgrep 0.3.1](https://github.com/rakivo/rawgrep/releases/tag/v0.3.1) shipped Linux x86_64 binaries for direct ext4 searches.

## xfd

† [Hyperfine · 97k Linux files · timings and peak memory](README.md#file-discovery)

| Find files | `xfd --no-cache` | `xfd` | `bfd` | `fd` | `bfs` | `find` |
|---|---:|---:|---:|---:|---:|---:|
| Empty files † | **39.29 ms** | — | 68.25 ms | 107.88 ms | — | — |
| Empty files + dirs † | **39.27 ms** | — | 125.06 ms | 153.60 ms | — | — |
| `-S +1m` † | **39.39 ms** | — | 68.08 ms | 153.98 ms | — | — |
| Default † | **40.21 ms** | — | 69.00 ms | 72.42 ms | — | — |
| Symlinks | 39.31 ms | **4.05 ms** | 65.42 ms | 65.39 ms | 66.34 ms | 310 ms |
| C files | 39.43 ms | **4.32 ms** | 65.36 ms | 65.41 ms | 68.32 ms | 310 ms |
| Unrestricted · `-u` | 50.51 ms | **9.36 ms** | 68.79 ms | 67.36 ms | — | — |
| JPEG files · no hits | 50.11 ms | **7.61 ms** | 68.19 ms | 66.75 ms | — | — |

## xdu

| Disk usage | `xdu --no-cache` | `xdu` | `bdu` | `du` | `dust` | `dua` | `gdu` |
|---|---:|---:|---:|---:|---:|---:|---:|
| Kernel · disk usage | 40.36 ms | **9.97 ms** | 66.11 ms | 178 ms | 108 ms | 69.79 ms | 76.86 ms |
| Kernel · apparent size | 40.41 ms | **10.07 ms** | 66.13 ms | — | 107 ms | 69.51 ms | 76.52 ms |
| Kernel · depth 2 | 41.16 ms | **11.02 ms** | 68.24 ms | 180 ms | 115 ms | — | 77.43 ms |
| Kernel · one thread | 153 ms | **10.25 ms** | 153 ms | 178 ms | — | — | — |
| Rust repo · disk usage | **2.47 ms** | 2.47 ms | 4.91 ms | 5.61 ms | 6.47 ms | 5.69 ms | 9.28 ms |

## xjq

| JSON | `xjq` | `bjq` | `jq` | `jaq` | `gojq` |
|---|---:|---:|---:|---:|---:|
| Filter and project · 750k | **8.77 ms** | 97.03 ms | 1.65 s | 1.48 s | 2.24 s |
| Extract `.user.name` | **2.73 ms** | 16.22 ms | 244 ms | 226 ms | 441 ms |
| Filter and project · 150k | **3.48 ms** | 20.94 ms | 348 ms | 296 ms | 445 ms |
| Compact JSON | **5.68 ms** | 22.23 ms | 592 ms | 308 ms | 512 ms |
| Regex filter | **3.16 ms** | 1.42 s | 384 ms | 465 ms | 488 ms |
| Group by status | **2.49 ms** | 372 ms | 454 ms | 213 ms | 386 ms |
| Extract name · `-S -r` | **5.24 ms** | 17.79 ms | 236 ms | 252 ms | — |
| `from_entries` · 5k | **2.66 ms** | 3.40 ms | 9.09 ms | 6.27 ms | — |

## xawk

† [Hyperfine · 59 MB log · AWK expressions](README.md#awk-filters)

| AWK | `xawk` | `bawk` | `awk` | `mawk` | `gawk` |
|---|---:|---:|---:|---:|---:|
| Count records | **2.87 ms** | 9.71 ms | 841 ms | 11.04 ms | 37.00 ms |
| Format CSV · `printf` | **4.93 ms** | 95.19 ms | 709 ms | 187 ms | 242 ms |
| Sum CSV column 3 | **2.55 ms** | 13.70 ms | 510 ms | 72.57 ms | 77.13 ms |
| Print first field | **6.07 ms** | 15.95 ms | 886 ms | 105 ms | 113 ms |
| Count by key | **3.87 ms** | 14.44 ms | 846 ms | 77.60 ms | 85.89 ms |
| Regex filter | **6.47 ms** | 31.83 ms | 980 ms | 44.14 ms | 107 ms |
| Project TSV fields | **4.88 ms** | 31.86 ms | 483 ms | 116 ms | 204 ms |
| Replace URLs | **11.80 ms** | 39.45 ms | 1.38 s | 112 ms | 484 ms |
| `index($0, "ERROR")` † | **5.52 ms** | 81.53 ms | — | 30.87 ms | — |
| `index($0, "ERROR") > 0` † | **5.48 ms** | 84.68 ms | — | 32.12 ms | — |
| `/ERROR/ { print $0 }` † | **5.66 ms** | 12.31 ms | — | 28.15 ms | — |
| `index($0, "ERROR") == 0` † | **10.53 ms** | 98.59 ms | — | 59.10 ms | — |
| Count `ERROR` lines † | **3.08 ms** | 78.86 ms | — | 23.06 ms | — |

## xloc

| Count lines | `xloc --no-cache` | `xloc` | `scc` | `tokei` | `cloc` |
|---|---:|---:|---:|---:|---:|
| Kernel · all languages | 204 ms | **14.33 ms** | 1.22 s | 1.39 s | 21.20 s |
| Kernel · JSON output | 204 ms | **13.65 ms** | 1.25 s | 1.42 s | 21.19 s |
| Kernel · C and headers | 155 ms | **12.22 ms** | 852 ms | 1.06 s | 21.19 s |

## xsed

| 59 MB log | `xsed` | `sed` | `gsed` | `sd` |
|---|---:|---:|---:|---:|
| Replace numbers | **11.77 ms** | 2.02 s | 356 ms | 527 ms |
| Replace HTTP with HTTPS | **10.37 ms** | 257 ms | 195 ms | 408 ms |
| First match per line | **10.13 ms** | 181 ms | 125 ms | — |
| Print matching lines | **5.02 ms** | 286 ms | 98.88 ms | — |
| Backreference replacement | **10.51 ms** | 1.04 s | 118 ms | — |

## xsort

| Sort | `xsort` | `sort` | `gsort` | `uu-sort` |
|---|---:|---:|---:|---:|
| Ignore case · 16 MB | **8.02 ms** | 197 ms | 65.39 ms | 35.89 ms |
| Alphabetical · 16 MB | **7.52 ms** | 152 ms | 57.34 ms | 24.66 ms |
| Reverse · 16 MB | **7.45 ms** | 153 ms | 56.09 ms | 25.16 ms |
| Unique · 16 MB | **8.92 ms** | 161 ms | 57.72 ms | 32.71 ms |
| Numeric key · 29 MB CSV | **10.10 ms** | 185 ms | 68.94 ms | 72.24 ms |
| Sort log · 59 MB | **15.13 ms** | 298 ms | 74.52 ms | 51.89 ms |

## xcsv

| CSV | `xcsv` | `qsv` | `xan` | `mlr` | `csvtk` |
|---|---:|---:|---:|---:|---:|
| Column statistics | **4.72 ms** | 67.81 ms | 125 ms | — | — |
| Count 700k plain rows | **1.98 ms** | 23.55 ms | 13.11 ms | 93.51 ms | 181 ms |
| Count 380k quoted rows | **1.99 ms** | 23.25 ms | 19.67 ms | 65.92 ms | 121 ms |
| Select four columns | **5.96 ms** | 48.96 ms | 34.46 ms | 90.17 ms | 116 ms |
| Regex search | **3.97 ms** | 39.68 ms | 36.17 ms | 201 ms | 232 ms |
| City frequencies | **3.15 ms** | 35.05 ms | 32.69 ms | 66.52 ms | 115 ms |

## xyq

| Query | `xyq` | `yq` | `dasel` |
|---|---:|---:|---:|
| Deployment names · 8.4 MB | **2.70 ms** | 514 ms | 610 ms |
| Resource kinds · 844 KB | **1.69 ms** | 58.97 ms | 62.98 ms |
| YAML to JSON · 844 KB | **1.98 ms** | 84.61 ms | 75.02 ms |
| Nested ports · 3.7 MB | **2.04 ms** | 352 ms | 242 ms |
| TOML to JSON · 57 KB | **1.27 ms** | 502 ms | 5.25 ms |
| JSON to YAML · 176 KB | **1.50 ms** | 18.68 ms | 20.16 ms |

## Blood

[Five Blood tools](https://blood-lang.org/) · 20 tasks · no indexes or snapshots · [17 rows from the original run](results/raw/blood-pairs.json) · [3 hyperfine updates †](README.md#file-discovery)

| Task | eXtreme | Blood | Reference |
|---|---:|---:|---:|
| Literal `'fn '` | `xgrep` **11.07 ms** | `bgrep` 25.05 ms | `rg` 28.62 ms |
| Files with fn | `xgrep` **10.75 ms** | `bgrep` 24.37 ms | `rg` 41.24 ms |
| Count fn per file | `xgrep` **10.39 ms** | `bgrep` 24.38 ms | `rg` 40.80 ms |
| List files · Rust repo † | `xgrep` **2.80 ms** | `bgrep` 4.72 ms | `rg` 8.41 ms |
| List entries · Linux † | `xfd --no-cache` **40.21 ms** | `bfd` 69.00 ms | `fd` 72.42 ms |
| Symlinks | `xfd --no-cache` **49.78 ms** | `bfd` 67.12 ms | `fd` 68.46 ms |
| Empty files · Linux † | `xfd --no-cache` **39.29 ms** | `bfd` 68.25 ms | `fd` 107.88 ms |
| Disk usage · Rust repo | `xdu --no-cache` **3.93 ms** | `bdu` 6.00 ms | `du` 7.72 ms |
| Disk usage · Linux | `xdu --no-cache` **50.59 ms** | `bdu` 66.40 ms | `du` 194.80 ms |
| Extract names | `xjq` **4.77 ms** | `bjq` 17.12 ms | `jq` 229.04 ms |
| Filter and project | `xjq` **6.19 ms** | `bjq` 22.69 ms | `jq` 328.41 ms |
| Compact JSON | `xjq` **14.60 ms** | `bjq` 29.27 ms | `jq` 532.79 ms |
| Sum column 3 | `xawk` **5.82 ms** | `bawk` 17.62 ms | `awk` 383.07 ms |
| Print first field | `xawk` **11.13 ms** | `bawk` 17.35 ms | `awk` 678.03 ms |
| Filter errors and warnings | `xawk` **13.91 ms** | `bawk` 34.75 ms | `awk` 827.47 ms |
| Replace HTTP with HTTPS | `xsed` **28.52 ms** | `bawk` 44.25 ms | `gsed` 192.16 ms |
| Replace first GET | `xsed` **31.97 ms** | `bawk` 52.26 ms | `gsed` 129.40 ms |
| Print API v2 lines | `xsed` **11.15 ms** | `bgrep` 14.80 ms | `gsed` 101.91 ms |
| Count plain rows | `xcsv` **5.18 ms** | `bawk` 11.86 ms | `qsv` 26.57 ms |
| Select columns 1, 3, 4 | `xcsv` **10.92 ms** | `bawk` 36.53 ms | `qsv` 53.08 ms |

## How we measured

- Apple M5 Pro, macOS 26.6.2, warm OS file cache. Speedups use unrounded medians.
- The Linux comparisons use separate ext4 setups. Direct loopback access and regular filesystem reads have different costs. [Mounted image results](results/xgrep-vs-rawgrep-image.md) are separate.
- The original search benchmarks compare output line counts or `-c` totals with `rg`. Separate correctness tests check match text. The extra Blood cases compare output hashes. For line counters and rounded sizes from `dua`, `dust` and `gdu`, the benchmark checks for successful, nonempty output.

[All results](results) · [Raw measurements](results/raw) · [Run the benchmarks](README.md)
