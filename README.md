<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/extreme-tools-dark.svg">
    <img src="assets/extreme-tools.svg" alt="eXtreme Tools" width="864">
  </picture>
</h1>

## Install

```sh
curl -fsSL https://raw.githubusercontent.com/berezovyy/extreme-tools/main/install.sh | sh
```

macOS (Apple Silicon) and Linux (x86_64, arm64) · [Binaries](https://github.com/berezovyy/extreme-tools/releases/latest) · [Personal use only](LICENSE.md)

## Benchmarks

**[Fastest in all 69 standard macOS tests](bench/results)** on an Apple M5 Pro with indexes and snapshots off.

[xgrep](#xgrep) · [rawgrep](#linux-vs-rawgrep) · [xfd](#xfd) · [xdu](#xdu) · [xjq](#xjq) · [xawk](#xawk) · [xloc](#xloc) · [xsed](#xsed) · [xsort](#xsort) · [xcsv](#xcsv) · [xyq](#xyq) · [Blood](#blood)

[Full timings](bench/timings.md) · [Run the benchmarks](bench/README.md)

### xgrep

`xgrep` scans files directly. `--fast` uses a prebuilt index.

<picture>
  <source media="(max-width: 680px) and (prefers-color-scheme: dark)" srcset="assets/xgrep-mobile-dark.svg">
  <source media="(max-width: 680px)" srcset="assets/xgrep-mobile-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="assets/xgrep-dark.svg">
  <img src="assets/xgrep-light.svg" width="100%" alt="Six search benchmarks in milliseconds. xgrep --fast has the lowest time in four rows and plain xgrep in two.">
</picture>

<picture>
  <source media="(max-width: 680px) and (prefers-color-scheme: dark)" srcset="assets/xgrep-repository-mobile-dark.svg">
  <source media="(max-width: 680px)" srcset="assets/xgrep-repository-mobile-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="assets/xgrep-repository-dark.svg">
  <img src="assets/xgrep-repository-light.svg" width="100%" alt="Ten repository searches in milliseconds. Timings for xgrep and xgrep --fast alongside bgrep and rg.">
</picture>

[1 GiB PCRE2 search](bench/timings.md#1-gib-pcre2-search) · xgrep **36.8 ms** · bgrep 6.76 s · ripgrep 32.85 s

### Linux vs rawgrep

[1.5 GB text file on Linux ext4](bench/results/xgrep-vs-rawgrep.md) · median milliseconds

| Search | `xgrep` | `xgrep --fast` | `rawgrep --no-cache` | `rawgrep` |
|---|---:|---:|---:|---:|
| `-c "Sherlock Holmes"` | 64.4 | **63.0** | 1,408 | 1,532 |
| Five-way alternation `-c` | 105 | **102** | 551 | 336 |

### xfd

<picture>
  <source media="(max-width: 680px) and (prefers-color-scheme: dark)" srcset="assets/xfd-mobile-dark.svg">
  <source media="(max-width: 680px)" srcset="assets/xfd-mobile-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="assets/xfd-dark.svg">
  <img src="assets/xfd-light.svg" width="100%" alt="xfd file search benchmarks in milliseconds. Brackets mark the fastest time in each row.">
</picture>

### xdu

<picture>
  <source media="(max-width: 680px) and (prefers-color-scheme: dark)" srcset="assets/xdu-mobile-dark.svg">
  <source media="(max-width: 680px)" srcset="assets/xdu-mobile-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="assets/xdu-dark.svg">
  <img src="assets/xdu-light.svg" width="100%" alt="xdu disk usage benchmarks in milliseconds. Brackets mark the fastest time in each row.">
</picture>

### xjq

<picture>
  <source media="(max-width: 680px) and (prefers-color-scheme: dark)" srcset="assets/xjq-mobile-dark.svg">
  <source media="(max-width: 680px)" srcset="assets/xjq-mobile-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="assets/xjq-dark.svg">
  <img src="assets/xjq-light.svg" width="100%" alt="xjq JSON queries benchmarks in milliseconds. Brackets mark the fastest time in each row.">
</picture>

### xawk

<picture>
  <source media="(max-width: 680px) and (prefers-color-scheme: dark)" srcset="assets/xawk-mobile-dark.svg">
  <source media="(max-width: 680px)" srcset="assets/xawk-mobile-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="assets/xawk-dark.svg">
  <img src="assets/xawk-light.svg" width="100%" alt="xawk AWK processing benchmarks in milliseconds. Brackets mark the fastest time in each row.">
</picture>

### xloc

<picture>
  <source media="(max-width: 680px) and (prefers-color-scheme: dark)" srcset="assets/xloc-mobile-dark.svg">
  <source media="(max-width: 680px)" srcset="assets/xloc-mobile-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="assets/xloc-dark.svg">
  <img src="assets/xloc-light.svg" width="100%" alt="xloc line counts benchmarks in milliseconds. Brackets mark the fastest time in each row.">
</picture>

### xsed

<picture>
  <source media="(max-width: 680px) and (prefers-color-scheme: dark)" srcset="assets/xsed-mobile-dark.svg">
  <source media="(max-width: 680px)" srcset="assets/xsed-mobile-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="assets/xsed-dark.svg">
  <img src="assets/xsed-light.svg" width="100%" alt="xsed text replacement benchmarks in milliseconds. Brackets mark the fastest time in each row.">
</picture>

### xsort

<picture>
  <source media="(max-width: 680px) and (prefers-color-scheme: dark)" srcset="assets/xsort-mobile-dark.svg">
  <source media="(max-width: 680px)" srcset="assets/xsort-mobile-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="assets/xsort-dark.svg">
  <img src="assets/xsort-light.svg" width="100%" alt="xsort sorting benchmarks in milliseconds. Brackets mark the fastest time in each row.">
</picture>

### xcsv

<picture>
  <source media="(max-width: 680px) and (prefers-color-scheme: dark)" srcset="assets/xcsv-mobile-dark.svg">
  <source media="(max-width: 680px)" srcset="assets/xcsv-mobile-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="assets/xcsv-dark.svg">
  <img src="assets/xcsv-light.svg" width="100%" alt="xcsv CSV processing benchmarks in milliseconds. Brackets mark the fastest time in each row.">
</picture>

### xyq

<picture>
  <source media="(max-width: 680px) and (prefers-color-scheme: dark)" srcset="assets/xyq-mobile-dark.svg">
  <source media="(max-width: 680px)" srcset="assets/xyq-mobile-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="assets/xyq-dark.svg">
  <img src="assets/xyq-light.svg" width="100%" alt="xyq YAML queries benchmarks in milliseconds. Brackets mark the fastest time in each row.">
</picture>

### Blood

<picture>
  <source media="(max-width: 680px) and (prefers-color-scheme: dark)" srcset="assets/blood-mobile-dark.svg">
  <source media="(max-width: 680px)" srcset="assets/blood-mobile-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="assets/blood-dark.svg">
  <img src="assets/blood-light.svg" width="100%" alt="Median times for 20 tasks. eXtreme Tools had the lowest median in all 20 displayed comparisons across two runs.">
</picture>
