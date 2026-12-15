# Benchmarks

Results are in [results/](results), with raw timings in [results/raw/](results/raw).

## Run everything (macOS)

```sh
XTOOLS_PREFIX="$PWD/bin" ./install.sh
bench/install-rivals.sh                  # competitors, through Homebrew
bench/setup-corpora.sh                   # about 16 GB of disk, 3 GB of it downloaded subtitles

python3 -I bench/bench_xgrep.py          # xgrep vs rg, bgrep and grep
python3 -I bench/bench_suite.py          # the other 9 tools (one tool: --tool xjq)
python3 -I bench/make_chart.py           # README chart and summary table
```

Run them on an idle, plugged-in machine. The macOS suite takes about 30 minutes after the test data is ready.

## xgrep vs rawgrep (Linux)

`rawgrep` reads ext4 disks directly, so this benchmark creates an ext4 disk image inside a privileged Docker container.

```sh
mkdir -p dist && curl -fsSL https://github.com/berezovyy/extreme-tools/releases/latest/download/extreme-tools-linux-x86_64.tar.gz | tar -xz -C dist
sh bench/run_rawgrep_linux.sh               # filesystem set up like a partition on a real disk
DISK=image sh bench/run_rawgrep_linux.sh    # mounted image file, which xgrep can read directly
```

## How it is measured

- Median of repeated runs with `hyperfine`, after warm-up, so files are already in memory.
- Output goes to a pipe, like real use, not to `/dev/null`.
- Each tool's output is checked before it is timed. `†` marks a mismatch, and a mismatched rival does not count. `—` means the tool has no such feature. `dua`, `dust` and `gdu` print rounded sizes, so for them only a successful run is checked.
- `zero-cache` columns run with `--no-cache`. `snap` columns use the file-system snapshot, which is the default on macOS.
- Averages are geometric means.
- Scenarios that take over 12–15 seconds are timed once.
- The versions of all tools are listed in each result file.
