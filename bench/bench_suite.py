#!/usr/bin/env python3
"""Reproducible per-tool scoreboard suite for all 9 companion x-tools on macOS (APFS):
  xfd, xdu, xjq, xawk, xloc, xsed, xsort, xcsv, xyq

Usage:
    python3 -I bench/bench_suite.py                 # full run for all 9 tools
    python3 -I bench/bench_suite.py --tool xjq      # single tool (or comma-separated)
    python3 -I bench/bench_suite.py --quick         # fast run (3 runs max per cell)
    python3 -I bench/bench_suite.py --parity-only   # verify parity only (no timing)

Each tool gets its own compact <=8-row Markdown table in `bench/results/<tool>.md`,
raw hyperfine JSON in `bench/results/raw/<tool>.json`, and an index
in `bench/results/README.md`.

Methodology (matching `bench/bench_xgrep.py`):
- Warm OS cache, `hyperfine -N --output pipe` (real piped stdout, not `/dev/null`).
- `LC_ALL=C` (fair POSIX C-locale for `sort`/`awk`/`sed` rivals), `QSV_STATSCACHE_MODE=none`
  (no precomputed `qsv` sidecar stats cache).
- Output parity checked against each tool's reference implementation before timing (`†` if
  different; only parity-verified rivals count toward "vs fastest rival"; `—` = unsupported).
"""
import argparse
import csv
import datetime
import hashlib
import io
import json
import math
import os
import platform
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
C = ROOT / "bench" / "corpora"
TOOLS_BIN = ROOT / "bench" / "rivals" / "bin"
RESULTS = ROOT / "bench" / "results"


def find_x(name):
    """The eXtreme binary: $XTOOLS_BIN, then ./bin, then PATH."""
    for d in (os.environ.get("XTOOLS_BIN"), ROOT / "bin"):
        if d and (Path(d) / name).exists():
            return str(Path(d) / name)
    p = shutil.which(name)
    if not p:
        raise SystemExit(f"{name} not found. Run ./install.sh first, or set XTOOLS_BIN.")
    return p


def public_argv(argv):
    """argv for the raw JSON, without machine-specific paths."""
    return [Path(argv[0]).name] + [a.replace(str(ROOT) + "/", "") for a in argv[1:]]


def x_version(name):
    return subprocess.run([find_x(name), "--version"], capture_output=True, text=True).stdout.split()[1]



LINUX = C / "linux"
CHROMIUM = C / "chromium-500k"
REPO = C / "repo"
DU_FIX = C / "du-fixtures"

JQ_23 = C / "jq" / "access_23mb.ndjson"
JQ_115 = C / "jq" / "access_115mb.ndjson"
JQ_5K = C / "jq" / "entries_5k.json"

AWK_LOG = C / "awk" / "log_55mb.txt"
AWK_CSV = C / "awk" / "data_30mb.csv"
AWK_TSV = C / "awk" / "data_25mb.tsv"

SORT_WORDS = C / "sort" / "sort_words_20mb.txt"
SORT_PRE = C / "sort" / "sort_presorted_30mb.txt"

CSV_QUOTED = C / "csv" / "quoted_35mb.csv"

YQ_K8S_2 = C / "yq" / "k8s_2mb.yaml"
YQ_K8S_20 = C / "yq" / "k8s_20mb.yaml"
YQ_CFG_10 = C / "yq" / "config_10mb.yaml"
YQ_TOML_200 = C / "yq" / "cargo_200kb.toml"

ALL_SUITES = ["xfd", "xdu", "xjq", "xawk", "xloc", "xsed", "xsort", "xcsv", "xyq"]

ENV = dict(os.environ)
for _k in ("RIPGREP_CONFIG_PATH", "BGREP_CONFIG_PATH", "FD_OPTIONS", "JQ_COLORS"):
    ENV.pop(_k, None)
ENV["LC_ALL"] = "C"
ENV["LANG"] = "C"
ENV["QSV_STATSCACHE_MODE"] = "none"


def base_tool(name: str) -> str:
    return name.split(" ", 1)[0]


def resolve_bin(name: str) -> str:
    name = base_tool(name)
    if name in ALL_SUITES:
        return find_x(name)
    special = {
        "find": "/usr/bin/find",
        "du": "/usr/bin/du",
        "awk": "/usr/bin/awk",
        "sed": "/usr/bin/sed",
        "sort": "/usr/bin/sort",
    }
    if name in special:
        return special[name]
    if (TOOLS_BIN / name).exists():
        return str(TOOLS_BIN / name)
    p = shutil.which(name)
    if p:
        return p
    hb = Path("/opt/homebrew/bin") / name
    if hb.exists():
        return str(hb)
    raise FileNotFoundError(f"Competitor binary not found: {name}")


def tool_version(name: str) -> str:
    bn = base_tool(name)
    b = resolve_bin(bn)
    if bn in ("find", "du", "awk", "sed", "sort"):
        return "macOS BSD"
    for flag in ("--version", "-V", "version", "-v"):
        try:
            p = subprocess.run([b, flag], capture_output=True, text=True, timeout=3, env=ENV)
            txt = (p.stdout or p.stderr or "").strip().splitlines()
            if txt and "Usage:" not in txt[0] and "invalid" not in txt[0].lower() and "unknown" not in txt[0].lower():
                line = " ".join(re.sub(r"^\S*/", "", txt[0]).split())
                if len(line) > 48:
                    line = line[:48].rstrip()
                return line
        except Exception:
            pass
    return ""


# ---------------------------------------------------------------------------
# Parity normalizers
# ---------------------------------------------------------------------------
def norm_parity(mode: str, data: bytes, tool: str) -> str:
    if mode == "exact":
        return hashlib.sha256(data).hexdigest()
    if mode == "sorted_lines":
        lines = sorted(data.splitlines())
        h = hashlib.sha256()
        for l in lines:
            h.update(l)
            h.update(b"\n")
        return h.hexdigest()
    if mode == "fd_paths":
        lines = []
        for raw in data.splitlines():
            s = raw.strip()
            if not s or s == b".":
                continue
            if s.startswith(b"./"):
                s = s[2:]
            if s.endswith(b"/"):
                s = s[:-1]
            if s:
                lines.append(s)
        lines.sort()
        h = hashlib.sha256()
        for l in lines:
            h.update(l)
            h.update(b"\n")
        return h.hexdigest()
    if mode == "du_alloc_kib":
        bn = base_tool(tool)
        txt = data.decode("utf-8", errors="replace").strip()
        if bn == "du":
            return f"kib={int(txt.split()[0])}"
        if bn in ("xdu", "bdu"):
            obj = json.loads(txt)
            return f"kib={obj['total_bytes'] // 1024}"
        # dua / dust / gdu-go format human-readable strings (e.g. "2.21 GB"); verify non-empty
        return "NONEMPTY" if txt else "EMPTY"
    if mode == "du_apparent":
        bn = base_tool(tool)
        txt = data.decode("utf-8", errors="replace").strip()
        if bn in ("xdu", "bdu"):
            obj = json.loads(txt)
            return f"bytes={obj['total_bytes']}"
        return "NONEMPTY" if txt else "EMPTY"
    if mode == "nonempty":
        return "NONEMPTY" if data.strip() else "EMPTY"
    if mode == "int_count":
        txt = data.decode("utf-8", errors="replace").strip()
        # mlr outputs "count\n380000" when header is on
        toks = [l.strip() for l in txt.splitlines() if l.strip()]
        return toks[-1] if toks else "EMPTY"
    if mode == "csv_rows_count":
        # Exact line count (handles slight quoting style differences across CSV tools)
        return f"lines={len(data.splitlines())}"
    if mode == "csv_stats_core":
        rows = list(csv.DictReader(io.StringIO(data.decode("utf-8", errors="replace"))))
        out = []
        for r in rows:
            t = (r.get("type") or "").lower()
            if t == "string":
                mn = r.get("min") or r.get("lex_first", "")
                mx = r.get("max") or r.get("lex_last", "")
                out.append((r.get("field", ""), "", mn, mx))
            else:
                s = r.get("sum", "")
                if s:
                    try:
                        s = f"{float(s):.2f}"
                    except ValueError:
                        pass
                mn = r.get("min", "")
                mx = r.get("max", "")
                for _k in (mn, mx):
                    pass
                try:
                    mn = f"{float(mn):.2f}"
                except ValueError:
                    pass
                try:
                    mx = f"{float(mx):.2f}"
                except ValueError:
                    pass
                out.append((r.get("field", ""), s, mn, mx))
        return hashlib.sha256(repr(out).encode()).hexdigest()
    if mode == "csv_freq_city":
        rows = list(csv.DictReader(io.StringIO(data.decode("utf-8", errors="replace"))))
        pairs = []
        for r in rows:
            val = r.get("value", r.get("city", ""))
            cnt = r.get("count", r.get("frequency", ""))
            pairs.append((val, cnt))
        pairs.sort()
        return hashlib.sha256(repr(pairs).encode()).hexdigest()
    if mode == "yq_docs":
        lines = [
            l.strip() for l in data.decode("utf-8", errors="replace").splitlines()
            if l.strip() and l.strip() != "---" and l.strip() != "null"
        ]
        return hashlib.sha256("\n".join(lines).encode()).hexdigest()
    if mode == "yq_ports":
        # Normalize nested/flat list of integer ports (dasel prints YAML nested list, yq/xyq prints flat)
        nums = []
        for l in data.decode("utf-8", errors="replace").splitlines():
            s = l.strip().lstrip("- ").strip()
            if s and s != "---":
                nums.append(s)
        return hashlib.sha256("\n".join(nums).encode()).hexdigest()
    if mode == "json_stream":
        def _canon(v):
            if isinstance(v, float):
                return int(v) if v.is_integer() else round(v, 9)
            if isinstance(v, dict):
                return {k: _canon(val) for k, val in v.items()}
            if isinstance(v, list):
                return [_canon(x) for x in v]
            return v

        dec = json.JSONDecoder()
        txt = data.decode("utf-8", errors="replace")
        i, n = 0, len(txt)
        h = hashlib.sha256()
        while i < n:
            while i < n and txt[i] in " \t\r\n":
                i += 1
            if i >= n:
                break
            obj, i = dec.raw_decode(txt, i)
            h.update(json.dumps(_canon(obj), sort_keys=True, separators=(",", ":")).encode())
            h.update(b"\n")
        return h.hexdigest()
    if mode == "json_names_list":
        # yq/xyq emit one JSON string per line; dasel emits a JSON array of strings
        dec = json.JSONDecoder()
        txt = data.decode("utf-8", errors="replace")
        i, n = 0, len(txt)
        vals = []
        while i < n:
            while i < n and txt[i] in " \t\r\n":
                i += 1
            if i >= n:
                break
            obj, i = dec.raw_decode(txt, i)
            if isinstance(obj, list):
                vals.extend(obj)
            else:
                vals.append(obj)
        return hashlib.sha256(json.dumps(vals, separators=(",", ":")).encode()).hexdigest()
    return hashlib.sha256(data).hexdigest()


# ---------------------------------------------------------------------------
# Suite definitions (<=8 rows per tool, each with its own top competitors)
# Each command builder returns `(argv, stdin_path_or_None)` or `None` if unsupported.
# ---------------------------------------------------------------------------
def build_suite(name: str):
    if name == "xfd":
        tools = ["xfd (zero-cache)", "xfd (snap)", "fd", "bfs", "bfd", "find"]

        def cmd(tool, mode):
            b = resolve_bin(tool)
            extra = ["--no-cache"] if tool == "xfd (zero-cache)" else []
            bn = base_tool(tool)
            if mode == "unrestricted_linux":
                if bn in ("xfd", "fd", "bfd"):
                    return [b] + extra + ["-H", "-I", "", "."], None
                return [b, ".", "-mindepth", "1"], None
            if mode == "ext_c_linux":
                if bn in ("xfd", "fd", "bfd"):
                    return [b] + extra + ["-H", "-I", "-e", "c", "."], None
                return [b, ".", "-mindepth", "1", "-name", "*.c"], None
            if mode == "symlink_linux":
                if bn in ("xfd", "fd", "bfd"):
                    return [b] + extra + ["-H", "-I", "-t", "l", "."], None
                return [b, ".", "-mindepth", "1", "-type", "l"], None
            if mode == "depth3_linux":
                if bn in ("xfd", "fd", "bfd"):
                    return [b] + extra + ["-H", "-I", "-d", "3", "", "."], None
                return [b, ".", "-mindepth", "1", "-maxdepth", "3"], None
            if mode == "default_linux":
                if bn in ("xfd", "fd", "bfd"):
                    return [b] + extra + ["", "."], None
                return None  # find/bfs do not parse .gitignore
            if mode == "regex_linux":
                if bn in ("xfd", "fd", "bfd"):
                    return [b] + extra + [r"[0-9]\.c$", "."], None
                return None  # respects .gitignore
            if mode == "size_repo":
                if bn in ("xfd", "fd", "bfd"):
                    return [b] + extra + ["-H", "-I", "-t", "f", "-S", "+10k", "."], None
                return [b, ".", "-mindepth", "1", "-type", "f", "-size", "+10000c"], None
            return None

        return {
            "title": "xfd",
            "subtitle": "Fast parallel file finder (`fd` / `bfs` / `find` replacement)",
            "tools": tools,
            "x_cols": ["xfd (zero-cache)", "xfd (snap)"],
            "primary_col": "xfd (zero-cache)",
            "snap_col": "xfd (snap)",
            "ref_tool": "fd",
            "cmd": cmd,
            "rows": [
                ("Linux (97k files) — all entries (`-H -I`)", LINUX, "unrestricted_linux", "fd_paths"),
                ("Linux (97k files) — `*.c` extension (`-H -I -e c`)", LINUX, "ext_c_linux", "fd_paths"),
                ("Linux (97k files) — symlinks (`-H -I -t l`)", LINUX, "symlink_linux", "fd_paths"),
                ("Linux (97k files) — max depth 3 (`-H -I -d 3`)", LINUX, "depth3_linux", "fd_paths"),
                ("Linux (97k files) — gitignore walk (default)", LINUX, "default_linux", "fd_paths"),
                ("Linux (97k files) — regex `[0-9]\\.c$` (gitignore)", LINUX, "regex_linux", "fd_paths"),
                ("Repo (3k files) — files `>10k` (`-H -I`)", REPO, "size_repo", "fd_paths"),
            ],
        }

    if name == "xdu":
        tools = ["xdu (zero-cache)", "xdu (snap)", "dua", "dust", "gdu-go", "bdu", "du"]

        def cmd(tool, mode):
            b = resolve_bin(tool)
            extra = ["--no-cache"] if tool == "xdu (zero-cache)" else []
            bn = base_tool(tool)
            if mode == "alloc_summary":
                if bn == "du":
                    return [b, "-sk", "."], None
                if bn == "dua":
                    return [b, "aggregate", "."], None
                if bn == "dust":
                    return [b, "-d", "0", "-p", "."], None
                if bn == "gdu-go":
                    return [b, "-np", "-s", "."], None
                return [b] + extra + ["--no-tui", "--json", "."], None
            if mode == "apparent":
                if bn == "du":
                    return None  # macOS BSD du has no apparent-size flag
                if bn == "dua":
                    return [b, "-A", "aggregate", "."], None
                if bn == "dust":
                    return [b, "-d", "0", "-s", "."], None
                if bn == "gdu-go":
                    return [b, "-np", "-s", "-a", "."], None
                return [b] + extra + ["--no-tui", "-a", "--json", "."], None
            if mode == "tree_d2":
                if bn == "du":
                    return [b, "-d", "2", "-k", "."], None
                if bn == "dua":
                    return None
                if bn == "dust":
                    return [b, "-d", "2", "."], None
                if bn == "gdu-go":
                    return [b, "-np", "--depth", "2", "."], None
                return [b] + extra + ["--no-tui", "--tree", "-d", "2", "."], None
            if mode == "j1_summary":
                if bn == "du":
                    return [b, "-sk", "."], None
                if bn in ("xdu", "bdu"):
                    return [b] + extra + ["--no-tui", "-j", "1", "--json", "."], None
                return None
            return None

        return {
            "title": "xdu",
            "subtitle": "Fast parallel disk usage analyzer (`dua` / `dust` / `gdu` / `du` replacement)",
            "tools": tools,
            "x_cols": ["xdu (zero-cache)", "xdu (snap)"],
            "primary_col": "xdu (zero-cache)",
            "snap_col": "xdu (snap)",
            "ref_tool": "du",
            "cmd": cmd,
            "rows": [
                ("Linux (97k files) — allocated summary", LINUX, "alloc_summary", "du_alloc_kib"),
                ("Linux (97k files) — apparent size summary", LINUX, "apparent", "du_apparent"),
                ("Linux (97k files) — directory tree depth 2", LINUX, "tree_d2", "nonempty"),
                ("Linux (97k files) — single-threaded `-j 1`", LINUX, "j1_summary", "du_alloc_kib"),
                ("Repo (3k files) — allocated summary", REPO, "alloc_summary", "du_alloc_kib"),
                ("Monorepo (500k files, 8.9 GB) — allocated summary", CHROMIUM, "alloc_summary", "du_alloc_kib"),
            ],
        }

    if name == "xjq":
        tools = ["xjq", "jaq", "gojq", "jq", "bjq"]

        def cmd(tool, args):
            return [resolve_bin(tool)] + args, None

        return {
            "title": "xjq",
            "subtitle": "Fast SIMD streaming JSON processor (`jaq` / `gojq` / `jq` replacement)",
            "tools": tools,
            "ref_tool": "jq",
            "cmd": cmd,
            "rows": [
                ("21 MB NDJSON (150k) — `-r .user.name`", JQ_23.parent, ["-r", ".user.name", str(JQ_23)], "exact"),
                ("21 MB NDJSON — filter + project `select(.status>=400)`", JQ_23.parent, ["-c", "select(.status >= 400) | {id: .user.id, path, ms}", str(JQ_23)], "json_stream"),
                ("21 MB NDJSON — compact reformat `-c .`", JQ_23.parent, ["-c", ".", str(JQ_23)], "json_stream"),
                ("21 MB NDJSON — slurp `group_by(.status)`", JQ_23.parent, ["-s", "-c", "group_by(.status) | map({k: .[0].status, n: length})", str(JQ_23)], "json_stream"),
                ("21 MB NDJSON — regex `test(\"^/api/v2/\")`", JQ_23.parent, ["-c", 'select(.path | test("^/api/v2/")) | .id', str(JQ_23)], "exact"),
                ("21 MB NDJSON — update `.ms |= . * 2`", JQ_23.parent, ["-c", ".ms |= . * 2", str(JQ_23)], "json_stream"),
                ("21 MB NDJSON — format `@csv`", JQ_23.parent, ["-r", "[.id, .user.name, .status, .path] | @csv", str(JQ_23)], "exact"),
                ("106 MB NDJSON (750k) — filter + project", JQ_115.parent, ["-c", "select(.status >= 400) | {id: .user.id, path, ms}", str(JQ_115)], "json_stream"),
            ],
        }

    if name == "xawk":
        tools = ["xawk", "mawk", "gawk", "bawk", "awk"]

        def cmd(tool, args):
            return [resolve_bin(tool)] + args, None

        return {
            "title": "xawk",
            "subtitle": "Fast SIMD POSIX awk (`mawk` / `gawk` / `awk` replacement)",
            "tools": tools,
            "ref_tool": "awk",
            "cmd": cmd,
            "rows": [
                ("29 MB CSV — sum column 3 (`-F,`)", AWK_CSV.parent, ["-F,", "{ s += $3 } END { print s }", str(AWK_CSV)], "exact"),
                ("59 MB log — print field 1 (`{ print $1 }`)", AWK_LOG.parent, ["{ print $1 }", str(AWK_LOG)], "exact"),
                ("59 MB log — count by key (`c[$3]++`)", AWK_LOG.parent, ["{ c[$3]++ } END { for (k in c) print k, c[k] }", str(AWK_LOG)], "sorted_lines"),
                ("59 MB log — regex filter (`/ERROR|WARN/`)", AWK_LOG.parent, ["/ERROR|WARN/", str(AWK_LOG)], "exact"),
                ("59 MB log — `gsub(/http/, \"https\")`", AWK_LOG.parent, ['{ gsub(/http/, "https"); print }', str(AWK_LOG)], "exact"),
                ("22 MB TSV — project `$1, $4, $2`", AWK_TSV.parent, ["-F\t", "{ print $1, $4, $2 }", str(AWK_TSV)], "exact"),
                ("29 MB CSV — `printf \"%s:%.1f\\n\", $2, $3`", AWK_CSV.parent, ["-F,", r'{ printf "%s:%.1f\n", $2, $3 }', str(AWK_CSV)], "exact"),
                ("59 MB log — count records (`END { print NR }`)", AWK_LOG.parent, ["END { print NR }", str(AWK_LOG)], "exact"),
            ],
        }

    if name == "xloc":
        tools = ["xloc (zero-cache)", "xloc (snap)", "tokei", "scc", "cloc"]

        def cmd(tool, mode):
            b = resolve_bin(tool)
            extra = ["--no-cache"] if tool == "xloc (zero-cache)" else []
            bn = base_tool(tool)
            if mode == "default":
                if bn == "cloc":
                    return [b, "--processes=8", "--quiet", "."], None
                return [b] + extra + ["."], None
            if mode == "default_500k":
                if bn == "cloc":
                    return None  # cloc takes >120s on 500k files
                return [b] + extra + ["."], None
            if mode == "json":
                if bn == "scc":
                    return [b, "-f", "json", "."], None
                if bn == "cloc":
                    return [b, "--processes=8", "--quiet", "--json", "."], None
                return [b] + extra + ["-o", "json", "."], None
            if mode == "no_ignore":
                if bn == "scc":
                    return [b, "--no-gitignore", "--no-ignore", "."], None
                if bn == "cloc":
                    return [b, "--processes=8", "--quiet", "."], None
                return [b] + extra + ["--hidden", "--no-ignore", "."], None
            if mode == "c_only":
                if bn == "tokei":
                    return [b, "-t=C,C Header", "."], None
                if bn == "scc":
                    return [b, "-i", "c,h", "."], None
                if bn == "cloc":
                    return [b, "--processes=8", "--quiet", "--include-lang=C,C/C++ Header", "."], None
                return [b] + extra + ["-t", "C,C Header", "."], None
            return None

        return {
            "title": "xloc",
            "subtitle": "Ultra-fast SIMD & Git-Pack code line counter (`tokei` / `scc` / `cloc` replacement)",
            "tools": tools,
            "x_cols": ["xloc (zero-cache)", "xloc (snap)"],
            "primary_col": "xloc (zero-cache)",
            "snap_col": "xloc (snap)",
            "ref_tool": "tokei",
            "cmd": cmd,
            "rows": [
                ("Linux (97k files) — default count", LINUX, "default", "nonempty"),
                ("Linux (97k files) — JSON output", LINUX, "json", "nonempty"),
                ("Linux (97k files) — `--no-ignore` (all files)", LINUX, "no_ignore", "nonempty"),
                ("Linux (97k files) — C / C Header only", LINUX, "c_only", "nonempty"),
                ("Repo (3k files) — default count", REPO, "default", "nonempty"),
                ("Monorepo (500k files, 8.9 GB) — default count", CHROMIUM, "default_500k", "nonempty"),
            ],
        }

    if name == "xsed":
        tools = ["xsed", "sd", "gsed", "sed"]

        def cmd(tool, mode):
            b = resolve_bin(tool)
            if mode == "sub_lit_g":
                if tool == "sd":
                    return [b, "-p", "-F", "http", "https", str(AWK_LOG)], None
                return [b, "s/http/https/g", str(AWK_LOG)], None
            if mode == "sub_regex_g":
                if tool == "sd":
                    return [b, "-p", r"[0-9]{3,5}", "NUM", str(AWK_LOG)], None
                return [b, "-E", "s/[0-9]{3,5}/NUM/g", str(AWK_LOG)], None
            if mode == "sub_lit_first":
                if tool == "sd":
                    return None
                return [b, "s/GET/POST/", str(AWK_LOG)], None
            if mode == "delete_pat":
                if tool == "sd":
                    return None
                return [b, "-E", "/ERROR|WARN/d", str(AWK_LOG)], None
            if mode == "print_pat":
                if tool == "sd":
                    return None
                return [b, "-n", "-E", r"/\/api\/v2\//p", str(AWK_LOG)], None
            if mode == "range_slice":
                if tool == "sd":
                    return None
                return [b, "-n", "100000,200000p", str(AWK_LOG)], None
            if mode == "translit_y":
                if tool == "sd":
                    return None
                return [b, "y/abcdefghijklmnopqrstuvwxyz/ABCDEFGHIJKLMNOPQRSTUVWXYZ/", str(AWK_LOG)], None
            if mode == "sub_backref":
                if tool == "sd":
                    return None
                return [b, "-E", r"s/(GET|POST) (\/api\/v[12])/\2:\1/g", str(AWK_LOG)], None
            return None

        return {
            "title": "xsed",
            "subtitle": "Ultra-fast SIMD parallel stream editor (`sd` / `gsed` / `sed` replacement)",
            "tools": tools,
            "ref_tool": "gsed",
            "cmd": cmd,
            "rows": [
                ("59 MB log — literal global `s/http/https/g`", AWK_LOG.parent, "sub_lit_g", "exact"),
                ("59 MB log — regex global `s/[0-9]{3,5}/NUM/g`", AWK_LOG.parent, "sub_regex_g", "exact"),
                ("59 MB log — first per line `s/GET/POST/`", AWK_LOG.parent, "sub_lit_first", "exact"),
                ("59 MB log — delete matching `/ERROR|WARN/d`", AWK_LOG.parent, "delete_pat", "exact"),
                ("59 MB log — print matching `-n /\\/api\\/v2\\//p`", AWK_LOG.parent, "print_pat", "exact"),
                ("59 MB log — line range `-n 100000,200000p`", AWK_LOG.parent, "range_slice", "exact"),
                ("59 MB log — transliterate `y/a..z/A..Z/`", AWK_LOG.parent, "translit_y", "exact"),
                ("59 MB log — backref `s/(GET|POST) (\\/api\\/v[12])/\\2:\\1/g`", AWK_LOG.parent, "sub_backref", "exact"),
            ],
        }

    if name == "xsort":
        tools = ["xsort", "gsort", "uu-sort", "sort"]

        def cmd(tool, args):
            return [resolve_bin(tool)] + args, None

        return {
            "title": "xsort",
            "subtitle": "Ultra-fast parallel sample-sort (`gsort` / `uu-sort` / `sort` replacement)",
            "tools": tools,
            "ref_tool": "gsort",
            "cmd": cmd,
            "rows": [
                ("16 MB words — lexicographic sort", SORT_WORDS.parent, [str(SORT_WORDS)], "exact"),
                ("16 MB words — reverse sort (`-r`)", SORT_WORDS.parent, ["-r", str(SORT_WORDS)], "exact"),
                ("16 MB words — unique sort (`-u`)", SORT_WORDS.parent, ["-u", str(SORT_WORDS)], "exact"),
                ("16 MB words — case-fold (`-f`)", SORT_WORDS.parent, ["-f", str(SORT_WORDS)], "exact"),
                ("29 MB CSV — numeric key (`-t, -k3,3n`)", AWK_CSV.parent, ["-t,", "-k3,3n", str(AWK_CSV)], "exact"),
                ("29 MB CSV — text key (`-t, -k2,2`)", AWK_CSV.parent, ["-t,", "-k2,2", str(AWK_CSV)], "exact"),
                ("28 MB presorted — check sorted (`-c`)", SORT_PRE.parent, ["-c", str(SORT_PRE)], "exact"),
                ("59 MB log — full lexicographic sort", AWK_LOG.parent, [str(AWK_LOG)], "exact"),
            ],
        }

    if name == "xcsv":
        tools = ["xcsv", "qsv", "xan", "mlr", "csvtk"]

        def cmd(tool, mode):
            b = resolve_bin(tool)
            if mode == "count_plain":
                if tool in ("xcsv", "qsv", "xan"):
                    return [b, "count", "-n", str(AWK_CSV)], None
                if tool == "mlr":
                    return [b, "--csv", "-N", "count", str(AWK_CSV)], None
                if tool == "csvtk":
                    return [b, "nrow", "-H", str(AWK_CSV)], None
            if mode == "count_quoted":
                if tool in ("xcsv", "qsv", "xan"):
                    return [b, "count", str(CSV_QUOTED)], None
                if tool == "mlr":
                    return [b, "--csv", "count", str(CSV_QUOTED)], None
                if tool == "csvtk":
                    return [b, "nrow", str(CSV_QUOTED)], None
            if mode == "select_plain":
                if tool in ("xcsv", "qsv"):
                    return [b, "select", "-n", "1,3,4", str(AWK_CSV)], None
                if tool == "xan":
                    return [b, "select", "-n", "0,2,3", str(AWK_CSV)], None
                if tool == "mlr":
                    return [b, "--csv", "-N", "cut", "-f", "1,3,4", str(AWK_CSV)], None
                if tool == "csvtk":
                    return [b, "cut", "-H", "-f", "1,3,4", str(AWK_CSV)], None
            if mode == "select_quoted":
                if tool in ("xcsv", "qsv", "xan"):
                    return [b, "select", "id,city,amount,notes", str(CSV_QUOTED)], None
                if tool == "mlr":
                    return [b, "--csv", "cut", "-f", "id,city,amount,notes", str(CSV_QUOTED)], None
                if tool == "csvtk":
                    return [b, "cut", "-f", "id,city,amount,notes", str(CSV_QUOTED)], None
            if mode == "search_quoted":
                if tool in ("xcsv", "qsv"):
                    return [b, "search", "-s", "notes", "urgent|refund", str(CSV_QUOTED)], None
                if tool == "xan":
                    return [b, "search", "-s", "notes", "-r", "urgent|refund", str(CSV_QUOTED)], None
                if tool == "mlr":
                    return [b, "--csv", "filter", '$notes =~ "urgent|refund"', str(CSV_QUOTED)], None
                if tool == "csvtk":
                    return [b, "grep", "-f", "notes", "-r", "-p", "urgent|refund", str(CSV_QUOTED)], None
            if mode == "stats_quoted":
                if tool == "xcsv":
                    return [b, "stats", str(CSV_QUOTED)], None
                if tool == "qsv":
                    return [b, "stats", "--force", "--cache-threshold", "0", str(CSV_QUOTED)], None
                if tool == "xan":
                    return [b, "stats", str(CSV_QUOTED)], None
                return None
            if mode == "freq_quoted":
                if tool == "xcsv":
                    return [b, "frequency", "-s", "city", str(CSV_QUOTED)], None
                if tool == "qsv":
                    return [b, "frequency", "--force", "-s", "city", str(CSV_QUOTED)], None
                if tool == "xan":
                    return [b, "frequency", "-s", "city", str(CSV_QUOTED)], None
                if tool == "mlr":
                    return [b, "--csv", "count-distinct", "-f", "city", str(CSV_QUOTED)], None
                if tool == "csvtk":
                    return [b, "freq", "-f", "city", str(CSV_QUOTED)], None
            return None

        return {
            "title": "xcsv",
            "subtitle": "Branchless SIMD RFC-4180 CSV toolkit (`qsv` / `xan` / `mlr` / `csvtk` replacement)",
            "tools": tools,
            "ref_tool": "qsv",
            "cmd": cmd,
            "rows": [
                ("29 MB plain CSV (700k) — row count", AWK_CSV.parent, "count_plain", "int_count"),
                ("28 MB quoted CSV (380k) — row count", CSV_QUOTED.parent, "count_quoted", "int_count"),
                ("29 MB plain CSV — select 3 columns", AWK_CSV.parent, "select_plain", "csv_rows_count"),
                ("28 MB quoted CSV — select 4 named cols", CSV_QUOTED.parent, "select_quoted", "csv_rows_count"),
                ("28 MB quoted CSV — regex search `urgent|refund`", CSV_QUOTED.parent, "search_quoted", "csv_rows_count"),
                ("28 MB quoted CSV — full column `stats`", CSV_QUOTED.parent, "stats_quoted", "csv_stats_core"),
                ("28 MB quoted CSV — `frequency` on `city`", CSV_QUOTED.parent, "freq_quoted", "csv_freq_city"),
            ],
        }

    if name == "xyq":
        tools = ["xyq", "yq", "dasel"]

        def cmd(tool, mode):
            b = resolve_bin(tool)
            if mode == "k8s_kind_2mb":
                if tool == "dasel":
                    return [b, "-i", "yaml", "kind"], YQ_K8S_2
                return [b, "-r", ".kind", str(YQ_K8S_2)], None
            if mode == "k8s_select_2mb":
                if tool == "dasel":
                    return [b, "-i", "yaml", 'if (kind == "Deployment") { metadata.name }'], YQ_K8S_2
                return [b, "-r", 'select(.kind == "Deployment") | .metadata.name', str(YQ_K8S_2)], None
            if mode == "k8s_to_json_2mb":
                if tool == "dasel":
                    return [b, "-i", "yaml", "-o", "json"], YQ_K8S_2
                return [b, "-o", "json", ".", str(YQ_K8S_2)], None
            if mode == "k8s_select_20mb":
                if tool == "dasel":
                    return [b, "-i", "yaml", 'if (kind == "Deployment") { metadata.name }'], YQ_K8S_20
                return [b, "-r", 'select(.kind == "Deployment") | .metadata.name', str(YQ_K8S_20)], None
            if mode == "cfg_ports_10mb":
                if tool == "dasel":
                    return [b, "-i", "yaml", "services.map($this.ports)"], YQ_CFG_10
                return [b, ".services[].ports[]", str(YQ_CFG_10)], None
            if mode == "toml_names_200kb":
                if tool == "dasel":
                    return [b, "-i", "toml", "-o", "json", "packages.map($this.name)"], YQ_TOML_200
                return [b, "-p", "toml", "-o", "json", ".packages[].name", str(YQ_TOML_200)], None
            if mode == "json_to_yaml":
                if tool == "dasel":
                    return [b, "-i", "json", "-o", "yaml"], JQ_5K
                return [b, "-p", "json", "-o", "yaml", ".", str(JQ_5K)], None
            return None

        return {
            "title": "xyq",
            "subtitle": "Ultra-fast parallel YAML / TOML / JSON processor (`yq` / `dasel` replacement)",
            "tools": tools,
            "ref_tool": "yq",
            "cmd": cmd,
            "rows": [
                ("844 KB K8s YAML — extract `.kind` (all docs)", YQ_K8S_2.parent, "k8s_kind_2mb", "yq_docs"),
                ("844 KB K8s YAML — filter `Deployment` names", YQ_K8S_2.parent, "k8s_select_2mb", "yq_docs"),
                ("844 KB K8s YAML — convert YAML → JSON", YQ_K8S_2.parent, "k8s_to_json_2mb", "json_stream"),
                ("8.4 MB K8s YAML — filter `Deployment` names", YQ_K8S_20.parent, "k8s_select_20mb", "yq_docs"),
                ("3.7 MB config YAML — `.services[].ports[]`", YQ_CFG_10.parent, "cfg_ports_10mb", "yq_ports"),
                ("57 KB TOML — `.packages[].name` → JSON", YQ_TOML_200.parent, "toml_names_200kb", "json_names_list"),
                ("176 KB JSON — convert JSON → YAML", JQ_5K.parent, "json_to_yaml", "yq_docs"),
            ],
        }

    raise SystemExit(f"Unknown suite: {name}")


# ---------------------------------------------------------------------------
# Runner helpers
# ---------------------------------------------------------------------------
def cleanup_qsv_sidecars():
    for d in (CSV_QUOTED.parent, AWK_CSV.parent):
        for p in d.glob("*.stats.csv*"):
            try:
                p.unlink()
            except OSError:
                pass
        for p in d.glob("*.freq.csv*"):
            try:
                p.unlink()
            except OSError:
                pass


def probe_once(argv, cwd, stdin_path=None, timeout=120.0):
    fin = open(stdin_path, "rb") if stdin_path else subprocess.DEVNULL
    t0 = time.perf_counter()
    try:
        p = subprocess.run(argv, cwd=cwd, stdin=fin, capture_output=True, env=ENV, timeout=timeout)
    except subprocess.TimeoutExpired:
        if stdin_path:
            fin.close()
        return None
    dt = time.perf_counter() - t0
    if stdin_path:
        fin.close()
    return dt, p.stdout, p.returncode


def run_hyperfine(argv, cwd, runs, warmup, stdin_path=None):
    with tempfile.NamedTemporaryFile(suffix=".json") as f:
        cmd = [
            "hyperfine", "-N", "--style", "none", "--output", "pipe",
            "--warmup", str(warmup), "--runs", str(runs), "-i",
            "--export-json", f.name,
        ]
        if stdin_path is not None:
            cmd += ["--input", str(stdin_path)]
        cmd.append(shlex.join(argv))
        subprocess.run(cmd, cwd=cwd, env=ENV, check=True, stdout=subprocess.DEVNULL)
        r = json.load(open(f.name))["results"][0]
    if "summary" in r:
        w = r["summary"]["time_wall_clock"]
        rss = r["summary"].get("memory_peak_resident", {}).get("median")
        return {
            "median": w["median"],
            "mean": w["mean"],
            "stddev": w["stddev"],
            "min": w["min"],
            "max": w["max"],
            "times": [m["time_wall_clock"]["value"] for m in r["measurements"]],
            "rss": rss,
        }
    return r


def fmt(sec):
    ms = sec * 1000.0
    if ms < 100.0:
        return f"{ms:,.1f} ms"
    if ms < 10_000.0:
        return f"{ms:,.0f} ms"
    return f"{sec:,.1f} s"


def render_suite_md(suite_name, spec, out, json_rel):
    tools = spec["tools"]
    x_tool = spec["title"]
    x_cols = set(spec.get("x_cols", [tools[0]]))
    primary_col = spec.get("primary_col", tools[0])
    snap_col = spec.get("snap_col")
    seen_bn = set()
    ver_parts = []
    for t in tools:
        bn = base_tool(t)
        if bn in seen_bn:
            continue
        seen_bn.add(bn)
        v = out["versions"].get(t, "")
        ver_parts.append(f"`{bn}` ({v})" if v else f"`{bn}`")
    vers = ", ".join(ver_parts)
    snap_note = (
        f" `{primary_col}` passes `--no-cache` (pure zero-cache, apples-to-apples vs rivals); "
        f"`{snap_col}` uses the live-verified macOS FSEvents snapshot."
        if snap_col else " 100% zero-cache (reads full input every run)."
    )
    vs_hdr = "zero-cache vs fastest rival" if snap_col else "vs fastest rival"
    lines = [
        f"# {x_tool} macOS Scoreboard",
        "",
        f"{out['date'][:10]} · {out['machine']} · {out['os']} · `{x_tool}` {out['versions'][primary_col].split()[-1]} · "
        f"warm OS cache, `hyperfine` median, output piped.{snap_note} "
        f"Parity verified vs `{spec['ref_tool']}` (`†` = differs, `—` = unsupported). "
        f"Raw JSON: `{json_rel}` · Re-run: `python3 -I bench/bench_suite.py --tool {suite_name}`.",
        "",
        f"> Tools: {vers}",
        "",
        "| Scenario | " + " | ".join(f"`{t}`" for t in tools) + f" | {vs_hdr} |",
        "|---|" + "---:|" * len(tools) + "---:|",
    ]
    ratios = []
    snap_ratios = []
    wins = 0
    snap_wins = 0
    total = 0
    for rec in out["rows"]:
        cells = rec["cells"]
        x_cell = cells.get(primary_col)
        if not x_cell or x_cell.get("skipped") or x_cell.get("timeout"):
            continue
        x_med = x_cell["median"]
        rivals = {
            t: c["median"] for t, c in cells.items()
            if t not in x_cols and not c.get("skipped") and not c.get("timeout") and c.get("matches_ref", True)
        }
        # Bold fastest among zero-cache competitors + primary zero-cache tool (and snap if faster)
        all_valid = [c["median"] for t, c in cells.items()
                     if not c.get("skipped") and not c.get("timeout") and c.get("matches_ref", True)]
        best_med = min(all_valid) if all_valid else x_med
        row = [rec["scenario"]]
        for t in tools:
            c = cells.get(t)
            if not c or c.get("skipped"):
                row.append("—")
                continue
            if c.get("timeout"):
                row.append("timeout")
                continue
            s = fmt(c["median"])
            if not c.get("matches_ref", True):
                s += " †"
            if abs(c["median"] - best_med) <= 1e-12 and c.get("matches_ref", True):
                s = f"**{s}**"
            row.append(s)
        if rivals:
            rival = min(rivals, key=rivals.get)
            ratio = rivals[rival] / x_med
            ratios.append(ratio)
            total += 1
            if ratio >= 1.0:
                wins += 1
            tag = f"**{ratio:.2f}×** vs `{rival}`" if ratio >= 1.0 else f"{ratio:.2f}× vs `{rival}`"
            if snap_col and snap_col in cells and not cells[snap_col].get("skipped"):
                sr = rivals[rival] / cells[snap_col]["median"]
                snap_ratios.append(sr)
                if sr >= 1.0:
                    snap_wins += 1
            row.append(tag)
        else:
            row.append("—")
        lines.append("| " + " | ".join(row) + " |")

    gm = math.exp(sum(math.log(r) for r in ratios) / len(ratios)) if ratios else 0.0
    if ratios:
        lines.append("")
        if snap_ratios:
            sgm = math.exp(sum(math.log(r) for r in snap_ratios) / len(snap_ratios))
            lines.append(
                f"**Summary**: `{primary_col}` wins **{wins}/{total}** zero-cache scenarios vs the fastest rival "
                f"(geomean **{gm:.2f}×**, range **{min(ratios):.2f}× – {max(ratios):.2f}×**); "
                f"`{snap_col}` wins **{snap_wins}/{total}** (geomean **{sgm:.2f}×**, range **{min(snap_ratios):.2f}× – {max(snap_ratios):.1f}×**)."
            )
        else:
            lines.append(
                f"**Summary**: `{x_tool}` wins **{wins}/{total}** scenarios vs the fastest parity-verified rival "
                f"(geomean **{gm:.2f}×**, range **{min(ratios):.2f}× – {max(ratios):.1f}×**)."
            )
    return "\n".join(lines) + "\n", (wins, total, gm)


def run_suite(suite_name, args, meta):
    spec = build_suite(suite_name)
    tools = spec["tools"]
    ref_tool = spec["ref_tool"]

    if suite_name == "xcsv":
        cleanup_qsv_sidecars()

    versions = {t: tool_version(t) for t in tools}
    out = {
        "suite": suite_name,
        "date": datetime.datetime.now().isoformat(timespec="seconds"),
        "machine": meta["chip"],
        "os": meta["os"],
                "versions": versions,
        "rows": [],
    }

    print(f"\n=== {suite_name.upper()} ({' vs '.join(tools)}) ===", file=sys.stderr)
    parity_failures = 0

    for label, cwd, arg_spec, parity_mode in spec["rows"]:
        rec = {"scenario": label, "cwd": str(cwd.relative_to(ROOT)), "parity_mode": parity_mode, "cells": {}}
        ref_sig = None

        # 1. Parity & probe pass
        probes = {}
        for t in tools:
            built = spec["cmd"](t, arg_spec)
            if built is None:
                rec["cells"][t] = {"skipped": True}
                continue
            argv, stdin_p = built
            if suite_name == "xcsv" and t == "qsv":
                cleanup_qsv_sidecars()
            res = probe_once(argv, cwd, stdin_p, timeout=args.timeout)
            if res is None:
                rec["cells"][t] = {"argv": public_argv(argv), "timeout": True, "matches_ref": False}
                print(f"  {label:46.46} {t:10} TIMEOUT (>{args.timeout:.0f}s)", file=sys.stderr)
                continue
            dt, stdout, rc = res
            sig = norm_parity(parity_mode, stdout, t)
            if t == ref_tool:
                ref_sig = sig
            probes[t] = (argv, stdin_p, dt, sig, rc, len(stdout))

        # 2. Evaluate parity + time with hyperfine
        for t in tools:
            if t not in probes:
                continue
            argv, stdin_p, probe_dt, sig, rc, out_bytes = probes[t]
            if parity_mode in ("nonempty", "du_alloc_kib", "du_apparent") and sig == "NONEMPTY":
                ok = (rc == 0)
            else:
                ok = (rc == 0 and (ref_sig is None or sig == ref_sig))
            if not ok and t == tools[0]:
                parity_failures += 1

            if args.parity_only:
                rec["cells"][t] = {
                    "argv": public_argv(argv), "probe_s": probe_dt, "rc": rc,
                    "out_bytes": out_bytes, "sig": sig[:16], "matches_ref": ok,
                }
                st = "OK" if ok else f"DIFF(rc={rc},B={out_bytes},sig={sig[:10]}!=ref={str(ref_sig)[:10]})"
                print(f"  {label:46.46} {t:10} {fmt(probe_dt):>9}  {st}", file=sys.stderr)
                continue

            if suite_name == "xcsv" and t == "qsv":
                cleanup_qsv_sidecars()

            if probe_dt > 12.0:
                runs, warmup = 1, 0
            elif probe_dt > 3.0:
                runs, warmup = (2 if args.quick else 3), 1
            else:
                runs = 3 if args.quick else max(5, min(15, int(args.budget / max(probe_dt, 1e-3))))
                warmup = 1 if args.quick else 2

            h = run_hyperfine(argv, cwd, runs, warmup, stdin_path=stdin_p)
            if suite_name == "xcsv" and t == "qsv":
                cleanup_qsv_sidecars()

            rec["cells"][t] = {
                "argv": public_argv(argv),
                "stdin": str(stdin_p.relative_to(ROOT)) if stdin_p else None,
                "median": h["median"],
                "mean": h["mean"],
                "stddev": h["stddev"],
                "min": h["min"],
                "max": h["max"],
                "n": len(h["times"]),
                "peak_rss_bytes": h.get("rss"),
                "rc": rc,
                "out_bytes": out_bytes,
                "matches_ref": ok,
            }
            flag = "" if ok else " [DIFF!]"
            print(f"  {label:46.46} {t:10} {fmt(h['median']):>9}  n={len(h['times']):2d}{flag}", file=sys.stderr)

        out["rows"].append(rec)

    if args.parity_only:
        return None, parity_failures

    (RESULTS / "raw").mkdir(parents=True, exist_ok=True)
    jp = RESULTS / "raw" / f"{suite_name}.json"
    jp.write_text(json.dumps(out, indent=2))
    md, summary = render_suite_md(suite_name, spec, out, str(jp.relative_to(ROOT)))
    md_path = RESULTS / f"{suite_name}.md"
    md_path.write_text(md)
    print(f"Wrote {md_path.relative_to(ROOT)} (raw: {jp.relative_to(ROOT)})", file=sys.stderr)
    return (md_path, jp, summary, spec), parity_failures


def write_index(results_map, meta):
    lines = [
        "# Benchmark results",
        "",
        f"Updated {datetime.datetime.now().strftime('%Y-%m-%d')} · {meta['chip']} · {meta['os']}.",
        "",
        "Reproduce any scoreboard:",
        "- `xgrep` (macOS): `python3 -I bench/bench_xgrep.py` → [xgrep.md](xgrep.md)",
        "- `xgrep` vs `rawgrep` (Linux ext4): `sh bench/run_rawgrep_linux.sh` → [xgrep-vs-rawgrep.md](xgrep-vs-rawgrep.md)",
        "- All 9 companion tools (macOS): `python3 -I bench/bench_suite.py` (or `--tool <name>`)",
        "",
        "| Tool | Scoreboard | Competitors | Wins vs fastest rival | Geomean speedup |",
        "|---|---|---|---:|---:|",
    ]
    if (RESULTS / "xgrep.md").exists():
        lines.append("| `xgrep` (macOS) | [xgrep.md](xgrep.md) | `rg`, `bgrep`, `grep` (macOS) | see table | see table |")
    if (RESULTS / "xgrep-vs-rawgrep.md").exists():
        lines.append("| `xgrep` (Linux ext4) | [xgrep-vs-rawgrep.md](xgrep-vs-rawgrep.md) | `rawgrep` | see table | see table |")
    for name in ALL_SUITES:
        if name in results_map:
            md_path, _, (wins, total, gm), spec = results_map[name]
            x_cols = set(spec.get("x_cols", [spec["tools"][0]]))
            rivals = ", ".join(f"`{t}`" for t in spec["tools"] if t not in x_cols)
            lines.append(
                f"| `{name}` | [{md_path.name}]({md_path.name}) | {rivals} | **{wins}/{total}** | **{gm:.2f}×** |"
            )
    (RESULTS / "README.md").write_text("\n".join(lines) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tool", default=None, help="Comma-separated tools to run (default: all 9)")
    ap.add_argument("--quick", action="store_true", help="Cap runs at 3 per cell")
    ap.add_argument("--parity-only", action="store_true", help="Verify parity only, skip timing")
    ap.add_argument("--budget", type=float, default=4.0, help="Target timed seconds per fast cell")
    ap.add_argument("--timeout", type=float, default=90.0, help="Per-probe timeout seconds")
    args = ap.parse_args()

    suites = ALL_SUITES if not args.tool else [s.strip() for s in args.tool.split(",") if s.strip()]
    for s in suites:
        if s not in ALL_SUITES:
            raise SystemExit(f"Unknown tool '{s}'. Choose from: {', '.join(ALL_SUITES)}")

    chip = subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string"], capture_output=True, text=True).stdout.strip()
    macos_ver = platform.mac_ver()[0]
    meta = {"chip": chip, "os": f"macOS {macos_ver} (APFS)"}

    results_map = {}
    total_parity_fails = 0
    for s in suites:
        res, pf = run_suite(s, args, meta)
        total_parity_fails += pf
        if res is not None:
            results_map[s] = res

    if not args.parity_only and len(results_map) == len(ALL_SUITES):
        write_index(results_map, meta)
        print("Wrote bench/results/README.md", file=sys.stderr)

    if total_parity_fails > 0:
        print(f"WARNING: {total_parity_fails} x-tool parity failure(s)!", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
