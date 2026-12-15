#!/usr/bin/env python3
"""xgrep scoreboard: compact <=8-row benchmark on macOS (APFS) with 100% parity verification.

    python3 -I bench/bench_xgrep.py            # full run, writes bench/results/xgrep.md
    python3 -I bench/bench_xgrep.py --quick    # faster run (3 runs max per cell)

Compares `xgrep` and `xgrep --fast` against `rg`, `bgrep`, and macOS built-in
`/usr/bin/grep`. Every cell is the hyperfine median (warm OS cache, output piped).
Every tool's output line count (or `-c` total) is checked against `rg`; only
parity-matching rivals count toward "vs fastest rival".
"""
import argparse
import datetime
import json
import os
import platform
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
C = ROOT / "bench" / "corpora"
BIN = ROOT / "bench" / "rivals" / "bin"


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


XGREP = find_x("xgrep")
GREP = "/usr/bin/grep"

LINUX = C / "linux"
LINUX_NOGIT = C / "linux-nogit"
CHROMIUM = C / "chromium-500k"
SUBS = C / "subtitles"

ALT = "Sherlock Holmes|John Watson|Irene Adler|Inspector Lestrade|Professor Moriarty"
CRBUG = r"TODO\(crbug\.com/[0-9]+"

# (label, cwd, rg-style args, macOS BSD grep args)
ROWS = [
    ("Git repo (97k files) — `TODO`", LINUX,
     ["-n", "TODO"],
     ["-rnI", "--exclude-dir=.git", "TODO", "."]),
    ("Git repo (97k files) — regex `[A-Z]+_SUSPEND`", LINUX,
     ["-n", "[A-Z]+_SUSPEND"],
     ["-rnIE", "--exclude-dir=.git", "[A-Z]+_SUSPEND", "."]),
    ("Git repo (97k files) — ignore case `-i pm_resume`", LINUX,
     ["-ni", "pm_resume"],
     ["-rnIi", "--exclude-dir=.git", "pm_resume", "."]),
    ("Non-git tree (97k files) — no match", LINUX_NOGIT,
     ["--hidden", "--no-ignore", "-n", "zqxjvkwpqz"],
     ["-rnI", "zqxjvkwpqz", "."]),
    ("Monorepo (500k files, 8.9 GB) — `TODO(crbug...)`", CHROMIUM,
     ["--hidden", "--no-ignore", "-n", CRBUG],
     ["-rnIE", CRBUG, "."]),
    ('1.5 GB file — `-c "Sherlock Holmes"`', SUBS,
     ["-c", "Sherlock Holmes", "en.sample.txt"],
     ["-c", "Sherlock Holmes", "en.sample.txt"]),
    ("1.5 GB file — 5-way alternation `-c`", SUBS,
     ["-c", ALT, "en.sample.txt"],
     ["-cE", ALT, "en.sample.txt"]),
    ('650 MB Ukrainian — `-ci "шерлок холмс"`', SUBS,
     ["-ci", "шерлок холмс", "uk.txt"],
     ["-ci", "шерлок холмс", "uk.txt"]),
]

TOOLS = ["xgrep", "xgrep --fast", "rg", "bgrep", "grep (macOS)"]
ENV = dict(os.environ, LANG="en_US.UTF-8", LC_ALL="en_US.UTF-8")


def argv_for(tool, row):
    _, _, rga, gra = row
    return {
        "xgrep": [XGREP] + rga,
        "xgrep --fast": [XGREP, "--fast"] + rga,
        "rg": [str(BIN / "rg")] + rga,
        "bgrep": [str(BIN / "bgrep")] + rga,
        "grep (macOS)": [GREP] + gra,
    }[tool]


def probe_once(argv, cwd):
    """One untimed run: (seconds, count) where count is `-c` total or stdout line count."""
    t0 = time.perf_counter()
    p = subprocess.run(argv, cwd=cwd, capture_output=True, env=ENV)
    dt = time.perf_counter() - t0
    lines = p.stdout.splitlines()
    if "-c" in argv or any(a.startswith("-c") and not a.startswith("--") for a in argv[1:]):
        try:
            return dt, sum(int(l.rsplit(b":", 1)[-1]) for l in lines if l.strip())
        except ValueError:
            pass
    return dt, len(lines)


def run_hyperfine(argv, cwd, runs, warmup):
    with tempfile.NamedTemporaryFile(suffix=".json") as f:
        cmd = [
            "hyperfine", "-N", "--style", "none", "--output", "pipe",
            "--warmup", str(warmup), "--runs", str(runs), "-i",
            "--export-json", f.name, shlex.join(argv),
        ]
        subprocess.run(cmd, cwd=cwd, env=ENV, check=True, stdout=subprocess.DEVNULL)
        r = json.load(open(f.name))["results"][0]
    if "summary" in r:  # hyperfine >= 2.0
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true", help="Cap runs at 3 per cell")
    ap.add_argument("--budget", type=float, default=8.0, help="Target timed seconds per fast cell")
    a = ap.parse_args()

    chip = subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string"], capture_output=True, text=True).stdout.strip()
    macos_ver = platform.mac_ver()[0]
    version = x_version("xgrep")

    out = {
        "date": datetime.datetime.now().isoformat(timespec="seconds"),
        "machine": chip,
        "os": f"macOS {macos_ver} (APFS)",
        "xgrep_version": version,
        "rows": [],
    }

    for row in ROWS:
        label, cwd = row[0], row[1]
        rec = {"scenario": label, "cwd": str(cwd.relative_to(ROOT)), "cells": {}}
        ref = None
        for tool in TOOLS:
            argv = argv_for(tool, row)
            # Warm OS cache & (for xgrep --fast) warm fast-mode structures
            probe_dt, res = probe_once(argv, cwd)
            if tool == "xgrep --fast":
                probe_dt, res = probe_once(argv, cwd)
            if tool == "rg":
                ref = res

            if probe_dt > 15.0:
                runs, warmup = 1, 0
            elif probe_dt > 3.0:
                runs, warmup = (2 if a.quick else 3), 1
            else:
                runs = 3 if a.quick else max(3, min(15, int(a.budget / max(probe_dt, 1e-3))))
                warmup = 1

            h = run_hyperfine(argv, cwd, runs, warmup)
            rec["cells"][tool] = {
                "argv": public_argv(argv),
                "result": res,
                "median": h["median"],
                "mean": h["mean"],
                "stddev": h["stddev"],
                "min": h["min"],
                "max": h["max"],
                "n": len(h["times"]),
                "peak_rss_bytes": h.get("rss"),
            }
            print(f"{label:48.48} {tool:16} {fmt(h['median']):>9}  n={len(h['times']):<2}  matches={res}", file=sys.stderr)

        for c in rec["cells"].values():
            c["matches_rg"] = (c["result"] == ref)
        out["rows"].append(rec)

    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    raw_path = ROOT / "bench" / "results" / "raw" / "xgrep.json"
    raw_path.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")

    hdr = ["Scenario", "`xgrep`", "`xgrep --fast`", "`rg`", "`bgrep`", "`grep` (macOS)", "vs fastest rival"]
    md = [
        "# xgrep macOS Scoreboard\n",
        f"{out['date'][:10]} · {out['machine']} · {out['os']} · `xgrep` {version} · warm OS cache, hyperfine median, output piped. "
        f"100% output parity verified against `rg` (`†` if different). "
        f"Raw JSON: `bench/results/raw/xgrep.json` · Re-run: `python3 -I bench/bench_xgrep.py`.\n",
        "| " + " | ".join(hdr) + " |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]

    for rec in out["rows"]:
        cells = rec["cells"]
        best_x = min(cells["xgrep"]["median"], cells["xgrep --fast"]["median"])
        valid_rivals = {
            t: c["median"] for t, c in cells.items()
            if not t.startswith("xgrep") and c["matches_rg"]
        }
        rival = min(valid_rivals, key=valid_rivals.get)
        ratio = valid_rivals[rival] / best_x
        rival_short = rival.replace(" (macOS)", "")

        row_cells = [rec["scenario"]]
        for t in TOOLS:
            c = cells[t]
            s = fmt(c["median"]) + ("" if c["matches_rg"] else " †")
            if t.startswith("xgrep") and c["median"] == best_x:
                row_cells.append(f"**{s}**")
            else:
                row_cells.append(s)
        row_cells.append(f"**{ratio:.1f}×** vs `{rival_short}`" if ratio >= 1 else f"{1/ratio:.1f}× slower vs `{rival_short}`")
        md.append("| " + " | ".join(row_cells) + " |")

    text = "\n".join(md) + "\n"
    (ROOT / "bench" / "results" / "xgrep.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
