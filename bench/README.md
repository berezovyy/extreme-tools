# Reproduce the benchmarks

From the repository root on an Apple Silicon Mac, run

```sh
./bench/run.sh
```

The runner prepares the inputs, installs missing competitors, checks outputs and writes a **new local README** with tables and light/dark SVGs for desktop and mobile. Open the results directory printed by the command. The default run leaves the published numbers alone.

## Pick a smaller run

| Command | Coverage |
|---|---|
| `./bench/run.sh --tool xawk --quick` | Try the workflow with 14 tasks and no source tree downloads |
| `./bench/run.sh --tool xgrep` | Linux kernel and rust-analyzer, indexes, PCRE2, compressed files, listing and large text |
| `./bench/run.sh --suite blood` | 20 comparisons against the five Blood tools |
| `./bench/run.sh --suite macos` | All ten tools and Blood, without Docker |
| `./bench/run.sh --suite rawgrep` | Linux ext4 partition and mounted image in Docker |
| `./bench/run.sh --charts-only` | Regenerate the latest local README and charts from saved samples |
| `./bench/run.sh --help` | All options and tool names |

Use `--quick` for two timed runs per command instead of seven. It keeps the full inputs and all selected cases, so large scans can still take a while. Use an idle, plugged-in machine for comparisons.

## Requirements

- Python 3.10+, curl, tar and the Xcode Command Line Tools on macOS. On macOS install Homebrew if you need the runner to install missing command-line tools. It uses the versions on your PATH or installs missing formulae. It fetches pinned Blood binaries separately.
- For the full run, start Docker with Linux amd64 support and allow privileged containers. Docker mounts a temporary 16 GiB ext4 image in each container. Host corpora and the Linux binary directory are read-only mounts. Use `--suite macos` to skip this. On Linux the default is the Docker suite only.
- Allow about 20 GB of host space for data plus space for the Docker image and packages. The large source trees, subtitle downloads and generated data are cached in `.bench/`. A single tool only prepares the data families it needs.

## Inputs and binaries

The runner uses release archives from `dist/`, then its local download cache, then the GitHub release. Archives must match [releases.sha256](releases.sha256). For an offline **binary** install, put `extreme-tools-macos-arm64.tar.gz` and, for Docker, `extreme-tools-linux-x86_64.tar.gz` in `dist/`. A fresh data cache still needs network access.

Use `XTOOLS_BIN` or `XTOOLS_LINUX_BIN` to test a directory of custom binaries. `XTOOLS_BASE_URL` selects a release mirror. `XTOOLS_BENCH_HOME` relocates all cached data and default reports. No sibling repository is required.

[Input checksums](data.sha256) cover the generated datasets, OpenSubtitles text, 1 GiB PCRE2 sample and source trees. [Pinned revisions](inputs.py) identify rust-analyzer and Linux. A checksum mismatch stops the run. Use a new cache directory to rebuild without deleting existing files.

## Read or regenerate a run

Results default to `.bench/runs/<timestamp>/`. To choose a location and later rebuild the report without installing any tools, run

```sh
./bench/run.sh --tool xjq --output .bench/my-json-run
./bench/run.sh --charts-only --output .bench/my-json-run
```

- **run.json** records machine details, versions, executable and input hashes, commands, validation results, individual times in seconds and peak RSS in bytes. Each row identifies its input and reference. Paths starting with `bench/corpora/` are relative to the benchmark cache. The Zstandard files are generated from the pinned repository.
- **README.md** displays median milliseconds from the saved samples. **assets/** contains the four SVG variants for each table. No chart timings are entered by hand.
- Native commands run through hyperfine with one warm-up, no shell and piped output. `--fast` indexes and default snapshots are warmed before timing. Plain searches and `--no-cache` runs are separate. Docker records its warm-up count per command. Hyperfine 2 reports median peak RSS. Older versions use a separate `/usr/bin/time` probe.
- Failed probes, failed timed exits and mismatches are excluded. Depending on the task, checks compare bytes, normalized paths, parsed CSV or JSON, or match counts. Line counters, directory trees and rounded disk summaries must also pass a known-answer check on a tiny C file or a 1 MiB file. On the full dataset these tools only have a nonempty-output check where formats differ. See each row’s check and signature. A run with exclusions exits nonzero.
- After an interruption, `--charts-only` can render a partial report from the last saved row. Keep `run.json` with the report.

### Refresh the project README

Maintainers can run `./bench/run.sh --charts-only --update-readme --output PATH_TO_FULL_RUN` after reviewing a complete seven-run result. This replaces the benchmark section in the project README and copies the raw data and charts to `bench/results/generated/`. Quick, partial, single-tool and failed runs cannot update the project README. Review the diff before publishing.

Run `python3 -I bench/test_runner.py` for offline checks.

## Historical measurements

The [original scoreboards](results/) and the following notes describe earlier runs. Some published medians came from separate optimization reports with no individual samples. Reruns use the installed build and the current machine. Older measurements are never substituted for failed or missing cells.

## Blood comparisons

Run `python3 -I bench/bench_blood.py --pairs` after setup to reproduce the original 20 cases. The [raw results](results/raw/blood-pairs.json) include commands, seven timings per tool, medians in seconds and reference output hashes. This run is separate from the standard suite. The original [README chart](../README.md#blood) retained 17 rows from this run. Three rows marked † use the [file discovery results](#file-discovery) below for all three columns.

- Search uses the pinned rust-analyzer checkout. File search uses the Linux source tree. Disk usage compares allocated KiB on both trees. Plain `xgrep` runs without an index and `xfd` and `xdu` use `--no-cache`.
- JSON queries use 150,000 NDJSON records. AWK, text and CSV tests use a 59 MB log or 700,000 headerless CSV rows. The `bawk` column selection applies only to this plain CSV input without quoted fields.
- We used the same machine, Blood versions and seven-round method as the supplemental run below, with `LC_ALL=C`. Each command must match the last column after sorting paths or search lines and normalizing counts. All other tasks require byte equality.

### Supplemental cases

After setup, run `python3 -I bench/bench_blood.py` with `zstd` on your path. This refreshes [15 supplemental cases](results/raw/blood.json) independently of the 69 standard tests. Timings are in seconds.

The [Blood benchmarks](https://blood-lang.org/) supplied the operations. All numbers here come from our own machine and inputs. We used macOS 26.6.2 on an M5 Pro, eXtreme Tools 0.1.0, bgrep 0.1.7, bfd 0.1.2, bdu 0.1.1, bjq 0.1.1 and bawk 0.1.1.

- **Search** — eight queries on the pinned rust-analyzer checkout, plus a search of 40 Zstandard files. The patterns and flags are in the [script](bench_blood.py).
- **File search** — three extra filters on the kernel tree. The JPEG query tests a scan with no hits.
- **Data** — two JSON queries and a literal log filter. The [standard suite](results/) covers the other queries and disk usage comparisons.

The supplemental script pipes stdout, warms each command once, then rotates command order across seven timed rounds. It measures process start through exit and checks output after each run. Searches compare sorted lines after removing leading `./` and omitting explicit zero counts for `-c`. JSON and AWK compare exact bytes. A failed command or mismatched output gets no median.

## File discovery

The † rows use a separate post-optimization report from `hyperfine -N --output pipe`. Each cell shows **median time in ms / peak RSS in MiB**. The report states that outputs matched. Raw samples and repeat counts were unavailable.

The Linux source tree has about 97k files. The rust-analyzer checkout has about 2.3k visible files. These runs used plain `xgrep` and `xfd --no-cache`. Dashes in the README mark unmeasured modes.

| Dataset | Filter | `xfd --no-cache` | `bfd` | `fd` |
|---|---|---:|---:|---:|
| Linux | Empty files · `-t f -t e` | **39.29** / 8.8 | 68.25 / 8.7 | 107.88 / 14.6 |
| Linux | Empty files and directories · `-t e` | **39.27** / 8.8 | 125.06 / 8.7 | 153.60 / 14.6 |
| Linux | `-S +1m` | **39.39** / 8.9 | 68.08 / 8.7 | 153.98 / 14.8 |
| Linux | Default | **40.21** / 12.2 | 69.00 / 10.0 | 72.42 / 15.7 |

| Tree · `--files` | `xgrep` | `bgrep` | `rg` |
|---|---:|---:|---:|
| rust-analyzer | **2.80** / 3.9 | 4.72 / 5.3 | 8.41 / 6.5 |
| Linux | **53.04** / 5.3 | 71.55 / 8.5 | 75.77 / 11.0 |

## AWK filters

The five [AWK rows marked †](../README.md#xawk) use reported medians from `hyperfine -N --output pipe`. The report states that outputs matched. Individual samples and repeat counts were unavailable. All five AWK filters read the same 59 MB log. The count expression was `index($0, "ERROR") { c++ } END { print c }`.

## xgrep vs rawgrep (Linux)

The [partition](results/xgrep-vs-rawgrep.md) and [mounted image](results/xgrep-vs-rawgrep-image.md) runs count literal and regular expression matches in a 1.5 GB text file. Both compare against ripgrep’s counts.

Use `./bench/run.sh --suite rawgrep` to repeat both layouts with the selected Linux build.

## Historical suite methodology

- Median of repeated runs with `hyperfine`, after warm-up, so files are already in memory.
- Output goes to a pipe, like real use, not to `/dev/null`.
- Each tool's output is checked before it is timed. `†` marks a mismatch, and a mismatched rival does not count. `—` means the tool has no such feature. `dua`, `dust` and `gdu` print rounded sizes, so for them only a successful run is checked.
- `zero-cache` columns run with `--no-cache`. `snap` columns use the file-system snapshot, which is the default on macOS.
- Averages are geometric means.
- Scenarios that take over 12–15 seconds are timed once.
- The versions of all tools are listed in each result file.
