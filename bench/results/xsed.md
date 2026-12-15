# xsed macOS Scoreboard

2026-12-15 · Apple M5 Pro · macOS 26.6.2 (APFS) · `xsed` 0.1.0 · warm OS cache, `hyperfine` median, output piped. 100% zero-cache (reads full input every run). Parity verified vs `gsed` (`†` = differs, `—` = unsupported). Raw JSON: `bench/results/raw/xsed.json` · Re-run: `python3 -I bench/bench_suite.py --tool xsed`.

> Tools: `xsed` (xsed 0.1.0), `sd` (sd 1.0.0), `gsed` (gsed (GNU sed) 4.10), `sed` (macOS BSD)

| Scenario | `xsed` | `sd` | `gsed` | `sed` | vs fastest rival |
|---|---:|---:|---:|---:|---:|
| 59 MB log — literal global `s/http/https/g` | **10.4 ms** | 408 ms | 195 ms | 257 ms | **18.79×** vs `gsed` |
| 59 MB log — regex global `s/[0-9]{3,5}/NUM/g` | **11.8 ms** | 527 ms | 356 ms | 2,018 ms | **30.27×** vs `gsed` |
| 59 MB log — first per line `s/GET/POST/` | **10.1 ms** | — | 125 ms | 181 ms | **12.29×** vs `gsed` |
| 59 MB log — delete matching `/ERROR|WARN/d` | **8.9 ms** | — | 116 ms | 728 ms | **12.96×** vs `gsed` |
| 59 MB log — print matching `-n /\/api\/v2\//p` | **5.0 ms** | — | 98.9 ms | 286 ms | **19.69×** vs `gsed` |
| 59 MB log — line range `-n 100000,200000p` | **3.1 ms** | — | 55.9 ms | 62.5 ms | **17.79×** vs `gsed` |
| 59 MB log — transliterate `y/a..z/A..Z/` | **10.2 ms** | — | 107 ms | 119 ms | **10.46×** vs `gsed` |
| 59 MB log — backref `s/(GET|POST) (\/api\/v[12])/\2:\1/g` | **10.5 ms** | — | 118 ms | 1,037 ms | **11.19×** vs `gsed` |

**Summary**: `xsed` wins **8/8** scenarios vs the fastest parity-verified rival (geomean **15.71×**, range **10.46× – 30.3×**).
