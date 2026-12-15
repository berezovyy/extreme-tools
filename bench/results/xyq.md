# xyq macOS Scoreboard

2026-12-15 · Apple M5 Pro · macOS 26.6.2 (APFS) · `xyq` 0.1.0 · warm OS cache, `hyperfine` median, output piped. 100% zero-cache (reads full input every run). Parity verified vs `yq` (`†` = differs, `—` = unsupported). Raw JSON: `bench/results/raw/xyq.json` · Re-run: `python3 -I bench/bench_suite.py --tool xyq`.

> Tools: `xyq` (xyq 0.1.0), `yq` (yq (https://github.com/mikefarah/yq/) version v4), `dasel` (3.12.0)

| Scenario | `xyq` | `yq` | `dasel` | vs fastest rival |
|---|---:|---:|---:|---:|
| 844 KB K8s YAML — extract `.kind` (all docs) | **1.7 ms** | 59.0 ms | 63.0 ms | **34.82×** vs `yq` |
| 844 KB K8s YAML — filter `Deployment` names | **1.8 ms** | 56.2 ms | 68.5 ms | **30.91×** vs `yq` |
| 844 KB K8s YAML — convert YAML → JSON | **2.0 ms** | 84.6 ms | 75.0 ms | **37.96×** vs `dasel` |
| 8.4 MB K8s YAML — filter `Deployment` names | **2.7 ms** | 514 ms | 610 ms | **190.50×** vs `yq` |
| 3.7 MB config YAML — `.services[].ports[]` | **2.0 ms** | 352 ms | 242 ms | **118.75×** vs `dasel` |
| 57 KB TOML — `.packages[].name` → JSON | **1.3 ms** | 502 ms | 5.2 ms | **4.15×** vs `dasel` |
| 176 KB JSON — convert JSON → YAML | **1.5 ms** | 18.7 ms | 20.2 ms | **12.47×** vs `yq` |

**Summary**: `xyq` wins **7/7** scenarios vs the fastest parity-verified rival (geomean **33.54×**, range **4.15× – 190.5×**).
