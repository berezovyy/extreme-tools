<h1 align="center">eXtreme Tools</h1>

<p align="center">
  <b>The command-line tools you use every day, rebuilt to be extremely fast.</b><br>
  <code>grep</code> · <code>find</code> · <code>du</code> · <code>jq</code> · <code>awk</code> · <code>sed</code> · <code>sort</code> · <code>yq</code> · CSV · line counting
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/speed-dark.svg">
    <img alt="Bar chart: how many times faster each eXtreme tool is than the standard tool. The same numbers are in the table below." src="assets/speed-light.svg" width="860">
  </picture>
</p>

**73 scenarios on macOS against 35 competing tools: the eXtreme tool was the fastest in every one**, with caches and indexes turned off. [See every result](bench/results) or [run them yourself](#run-the-benchmarks-yourself).

## Install

```sh
curl -fsSL https://raw.githubusercontent.com/berezovyy/extreme-tools/main/install.sh | sh
```

This puts all 10 tools in `~/.local/bin`. To install only some of them:

```sh
curl -fsSL https://raw.githubusercontent.com/berezovyy/extreme-tools/main/install.sh | sh -s -- xgrep xjq
```

You can also download an archive from [Releases](https://github.com/berezovyy/extreme-tools/releases/latest). Each tool is a single file with nothing else to install.

| Platform | Requirement |
|---|---|
| macOS | Apple Silicon, macOS 11 or newer |
| Linux x86_64 and arm64 | glibc 2.30 or newer (Ubuntu 20.04+, Debian 11+, Fedora 31+) |

## The tools

`xgrep`, `xfd`, `xjq`, `xawk`, `xsed`, `xsort` and `xyq` use the flags and output of the tools you already know.

| Tool | Use it instead of | Example |
|---|---|---|
| **`xgrep`** | `rg`, `grep` | `xgrep -n "TODO" src/` |
| **`xfd`** | `fd`, `find` | `xfd -e rs` |
| **`xdu`** | `dust`, `dua`, `du` | `xdu --tree -d 2 .` |
| **`xjq`** | `jq`, `jaq` | `xjq -c 'select(.status >= 400)' access.ndjson` |
| **`xawk`** | `gawk`, `mawk` | `xawk -F, '{ s += $3 } END { print s }' data.csv` |
| **`xloc`** | `tokei`, `scc`, `cloc` | `xloc .` |
| **`xsed`** | GNU `sed`, `sd` | `xsed -E 's/[0-9]+/N/g' app.log` |
| **`xsort`** | GNU `sort` | `xsort -t, -k3,3n data.csv` |
| **`xcsv`** | `qsv`, `xan` | `xcsv stats data.csv` |
| **`xyq`** | `yq`, `dasel` | `xyq '.metadata.name' deploy.yaml` |

## How much faster?

Measured on an Apple M5 Pro with macOS 26, with **no cache or index**. "Fastest rival" means whichever competitor won that scenario.

| Tool | Compared with | Average speedup | Range | vs fastest rival |
|---|---|---:|---:|---:|
| `xjq` | jq | **125×** | 90× – 189× | 17× |
| `xyq` | yq | **69×** | 12× – 397× | 34× |
| `xawk` | gawk | **26×** | 13× – 49× | 5.0× |
| `xsed` | GNU sed | **16×** | 10× – 30× | 16× |
| `xcsv` | qsv | **11×** | 8.2× – 14× | 8.4× |
| `xsort` | GNU sort | **6.4×** | 4.5× – 8.2× | 4.3× |
| `xloc` | tokei | **5.1×** | 1.4× – 6.9× | 4.3× |
| `xgrep` | ripgrep | **4.9×** | 1.1× – 10× | 3.8× |
| `xdu` | dust | **2.7×** | 2.6× – 2.8× | 1.5× |
| `xfd` | fd | **1.8×** | 1.7× – 3.1× | 1.6× |

### Code search: `xgrep`

`xgrep` needs no setup. Add `--fast` to keep an index that is checked against your live files on every search. The first `--fast` search builds it: about 2 seconds and 165 MB for the Linux kernel, 10 seconds and 825 MB for the 8.9 GB monorepo.

| Search | `xgrep` | `xgrep --fast` | `rg` | macOS `grep` |
|---|---:|---:|---:|---:|
| Linux kernel repo, 97k files: `[A-Z]+_SUSPEND` | 119 ms | **18.9 ms** | 1,201 ms | 21.9 s |
| Linux kernel repo: `-i pm_resume` | 120 ms | **10.9 ms** | 1,207 ms | 23.8 s |
| Monorepo, 486k files, 8.9 GB: `TODO(crbug…)` | 7,387 ms | **15.5 ms** | 7,798 ms | 100.4 s |
| One 1.5 GB file: `-c "Sherlock Holmes"` | **20.0 ms** | 20.0 ms | 122 ms | 5,565 ms |

Without the index, `xgrep` is 7–10× faster than `rg` in git repositories and 6–10× faster on huge files. In large folders that are not git repositories, reading the files is the bottleneck, so there it is about level with `rg` until you use `--fast`.

On Linux, the closest rival is [`rawgrep`](https://github.com/rakivo/rawgrep), which reads the disk directly. With both tools' caches on, `xgrep --fast` won all 8 scenarios, by 1.8× to 30×. With caches off, `xgrep` won 6 of 8 and was 1.1–1.8× slower on the 486k-file monorepo. On a mounted ext4 disk image, `xgrep` won all 8 without a cache too. Results: [ordinary disk](bench/results/xgrep-vs-rawgrep.md), [disk image](bench/results/xgrep-vs-rawgrep-image.md)

### Data processing

| Task | eXtreme | Standard tool | Speedup |
|---|---:|---:|---:|
| Filter 106 MB of JSON lines | `xjq` **8.8 ms** | `jq` 1,654 ms | **188×** |
| Read names from 8.4 MB of Kubernetes YAML | `xyq` **2.7 ms** | `yq` 514 ms | **190×** |
| Sum a column in a 29 MB CSV | `xawk` **2.5 ms** | `gawk` 77 ms | **30×** |
| Regex replace in a 59 MB log | `xsed` **11.8 ms** | GNU `sed` 356 ms | **30×** |
| Column statistics for a 28 MB CSV | `xcsv` **4.7 ms** | `qsv` 67.8 ms | **14×** |
| Sort a 59 MB log | `xsort` **15.1 ms** | GNU `sort` 74.5 ms | **4.9×** |

### On random data

Worried the tools are tuned for these files? [`bench_random.py`](bench/bench_random.py) invents new data on every run and compares the output too. One run, with every output matching:

| Task | eXtreme | Standard tool | Speedup |
|---|---:|---:|---:|
| YAML: read a nested key | `xyq` 3.2 ms | `yq` 59 ms | **18.3×** |
| Text: print field 2 | `xawk` 6.1 ms | `gawk` 111 ms | **18.1×** |
| JSON lines: filter and project | `xjq` 16.4 ms | `jq` 270 ms | **16.4×** |
| Text: regex replace | `xsed` 20.9 ms | GNU `sed` 209 ms | **10.0×** |
| 1.5 GB text: count a random word | `xgrep` 17.2 ms | `rg` 117 ms | **6.8×** |
| CSV: select 2 columns | `xcsv` 8.7 ms | `qsv` 42 ms | **4.8×** |
| Text: sort | `xsort` 24.1 ms | GNU `sort` 90 ms | **3.8×** |
| JSON lines: group and sum | `xjq` 135 ms | `jq` 434 ms | **3.2×** |
| Text: sum grouped by word length | `xawk` 74.0 ms | `gawk` 167 ms | **2.3×** |

Common filters, projections and replacements gain the most. The more complex programs here gained 2–3×.

## Fast and correct

- **Output is compared, not assumed.** A competitor only counts in a scenario if its output matches the reference tool. `dua`, `dust` and `gdu` print rounded sizes, so for them only a successful run is checked.
- **Tested against the originals.** 8,715 comparison tests, including randomized ones, check output and exit codes against `rg`, `fd`, `jq`, `gawk`, GNU `sed`, GNU `sort`, `qsv`, `yq` and others.
- **No hidden caches in the numbers.** On macOS, `xfd`, `xdu` and `xloc` normally keep a snapshot in `~/Library/Caches/x-fs` that makes repeat runs up to 350× faster than rivals. It is off in the averages above and shown in its own column in the [results](bench/results). Turn it off yourself with `--no-cache`.

## Run the benchmarks yourself

```sh
git clone https://github.com/berezovyy/extreme-tools && cd extreme-tools
XTOOLS_PREFIX="$PWD/bin" ./install.sh     # the same binaries everyone gets
bench/install-rivals.sh                   # competitors, through Homebrew

python3 -I bench/bench_random.py          # quick check on random data, no downloads
```

The full suite needs about 16 GB of test data. See [bench/README.md](bench/README.md).

## License

**Free for personal use. Commercial use is prohibited**, including paid work and any use in or for a company. The benchmark scripts are free for everyone. Full terms are in [LICENSE.md](LICENSE.md).
