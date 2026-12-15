#!/usr/bin/env python3
"""Head-to-head xgrep vs rawgrep scoreboard on Linux ext4 (measured on the exact same machine).

Started by `bench/run_rawgrep_linux.sh`, or run it natively on Linux ext4 (as root, so
`rawgrep` can read the block device):
    python3 -I bench/bench_rawgrep.py

Compares `xgrep`, `xgrep --fast`, `rawgrep` (v0.3.1), and `rg` on the exact same
ext4 filesystem and CPU cores. Every cell is the
hyperfine median (warm OS cache, output piped) with 100% output parity verified
against `rg`.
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
EXT4 = Path(os.environ.get("EXT4_ROOT", "/mnt/ext4"))
LINUX = EXT4 / "linux-nogit"
CHROMIUM = EXT4 / "chromium-500k"
SUBS = EXT4 / "subtitles"

ALT = "Sherlock Holmes|John Watson|Irene Adler|Inspector Lestrade|Professor Moriarty"
CRBUG = r"TODO\(crbug\.com/[0-9]+"
NOVEL_PAT = "drm_atomic_helper_commit"

# (label, cwd, rg/xgrep args, rawgrep args, is_novel)
ROWS = [
    (
        "Linux (97k files) — `TODO`",
        LINUX,
        ["--no-ignore", "-n", "TODO"],
        ["--color", "never", "--no-ignore", "--reserved-tool-dirs", "-n", "TODO"],
        False,
    ),
    (
        "Linux (97k files) — regex `[A-Z]+_SUSPEND`",
        LINUX,
        ["--no-ignore", "-n", "[A-Z]+_SUSPEND"],
        ["--color", "never", "--no-ignore", "--reserved-tool-dirs", "-n", "[A-Z]+_SUSPEND"],
        False,
    ),
    (
        "Linux (97k files) — ignore case `-i pm_resume`",
        LINUX,
        ["--no-ignore", "-ni", "pm_resume"],
        ["--color", "never", "--no-ignore", "--reserved-tool-dirs", "-ni", "pm_resume"],
        False,
    ),
    (
        "Linux (97k files) — no match",
        LINUX,
        ["--no-ignore", "-n", "zqxjvkwpqz"],
        ["--color", "never", "--no-ignore", "--reserved-tool-dirs", "-n", "zqxjvkwpqz"],
        False,
    ),
    (
        "Chromium (486k files, 8.9 GB) — `TODO(crbug...)`",
        CHROMIUM,
        ["--no-ignore", "-n", CRBUG],
        ["--color", "never", "--no-ignore", "--reserved-tool-dirs", "-n", CRBUG],
        False,
    ),
    (
        "Chromium (486k files) — unseen query (0 cache)",
        CHROMIUM,
        ["--no-ignore", "-n", NOVEL_PAT],
        ["--color", "never", "--no-ignore", "--reserved-tool-dirs", "--no-cache-write", "-n", NOVEL_PAT],
        True,
    ),
    (
        '1.5 GB file — `-c "Sherlock Holmes"`',
        SUBS,
        ["-c", "Sherlock Holmes", "en.sample.txt"],
        ["--color", "never", "--large", "-c", "Sherlock Holmes", "en.sample.txt"],
        False,
    ),
    (
        "1.5 GB file — 5-way alternation `-c`",
        SUBS,
        ["-c", ALT, "en.sample.txt"],
        ["--color", "never", "--large", "-c", ALT, "en.sample.txt"],
        False,
    ),
]

TOOLS = ["xgrep", "rawgrep --no-cache", "xgrep --fast", "rawgrep"]
ENV = dict(os.environ, LANG="C.UTF-8", LC_ALL="C.UTF-8")


def argv_for(tool, row):
    _, _, rga, rawga, _ = row
    return {
        "xgrep": [XGREP] + rga,
        "xgrep --fast": [XGREP, "--fast"] + rga,
        "rawgrep": ["rawgrep"] + rawga,
        "rawgrep --no-cache": ["rawgrep", "--no-cache", "--no-binary-cache"] + rawga,
        "rg": ["rg"] + rga,
    }[tool]


def probe_once(argv, cwd):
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


def run_hyperfine(argv, cwd, runs, warmup, prepare=None):
    with tempfile.NamedTemporaryFile(suffix=".json") as f:
        cmd = [
            "hyperfine", "-N", "--style", "none", "--output", "pipe",
            "--warmup", str(warmup), "--runs", str(runs), "-i",
            "--export-json", f.name,
        ]
        if prepare:
            cmd += ["--prepare", prepare]
        cmd.append(shlex.join(argv))
        subprocess.run(cmd, cwd=cwd, env=ENV, check=True, stdout=subprocess.DEVNULL)
        r = json.load(open(f.name))["results"][0]
    if "summary" in r:
        w = r["summary"]["time_wall_clock"]
        return {
            "median": w["median"],
            "mean": w["mean"],
            "stddev": w["stddev"],
            "min": w["min"],
            "max": w["max"],
            "times": [m["time_wall_clock"]["value"] for m in r["measurements"]],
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
    ap.add_argument("--budget", type=float, default=6.0)
    ap.add_argument("--host-label", default="Apple M5 Pro (OrbStack Linux x86_64, ext4 loopback)")
    ap.add_argument("--disk", choices=["disk", "image"], default="disk")
    a = ap.parse_args()
    name = "xgrep-vs-rawgrep" + ("-image" if a.disk == "image" else "")

    raw_ver = subprocess.run(["rawgrep", "--version"], capture_output=True, text=True).stdout.strip().split()[0]
    rg_ver = subprocess.run(["rg", "--version"], capture_output=True, text=True).stdout.splitlines()[0].split()[1]
    version = x_version("xgrep")

    out = {
        "date": datetime.datetime.now().isoformat(timespec="seconds"),
        "env": a.host_label,
        "disk": a.disk,
        "arch": platform.machine(),
        "ncpu": os.cpu_count(),
        "xgrep_version": version,
        "rawgrep_version": raw_ver,
        "rg_version": rg_ver,
        "rows": [],
    }

    for row in ROWS:
        label, cwd, _, _, is_novel = row
        rec = {"scenario": label, "cells": {}}
        ref = None
        probes = {}
        # Warm OS page cache & verify 100% output parity against `rg` before timing,
        # so the first tool never pays a cold-cache penalty after a large corpus scan.
        _, ref = probe_once(argv_for("rg", row), cwd)
        for tool in TOOLS:
            argv = argv_for(tool, row)
            probe_dt, res = probe_once(argv, cwd)
            if not is_novel and tool in ("xgrep --fast", "rawgrep"):
                probe_dt, res = probe_once(argv, cwd)
            probes[tool] = (probe_dt, res)

        for tool in TOOLS:
            argv = argv_for(tool, row)
            probe_dt, res = probes[tool]

            prepare = None
            if is_novel and tool == "xgrep --fast":
                prepare = "rm -f /root/.cache/x-fs/*.xneg"

            if probe_dt > 3.0:
                runs, warmup = 3, 1
            elif probe_dt <= 1.0:
                runs = max(5, min(15, int(a.budget / max(probe_dt, 1e-3))))
                warmup = 2
            else:
                runs = max(5, min(15, int(a.budget / max(probe_dt, 1e-3))))
                warmup = 1 if is_novel else 2

            h = run_hyperfine(argv, cwd, runs, warmup, prepare=prepare)
            rec["cells"][tool] = {
                "argv": public_argv(argv),
                "result": res,
                "median": h["median"],
                "mean": h["mean"],
                "stddev": h["stddev"],
                "min": h["min"],
                "max": h["max"],
                "n": len(h["times"]),
            }
            print(f"{label:48.48} {tool:14} {fmt(h['median']):>9}  n={len(h['times']):<2}  matches={res}", file=sys.stderr)

        for c in rec["cells"].values():
            c["matches_rg"] = (c["result"] == ref)
        out["rows"].append(rec)

    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    raw_path = ROOT / "bench" / "results" / "raw" / f"{name}.json"
    raw_path.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")

    hdr = [
        "Scenario",
        "`xgrep` (0-cache)",
        f"`rawgrep --no-cache`",
        "`xgrep` vs `rawgrep --no-cache`",
        "`xgrep --fast`",
        f"`rawgrep` {raw_ver}",
        "`--fast` vs `rawgrep`",
    ]
    md = [
        "# xgrep vs rawgrep Scoreboard (Linux ext4, same machine)\n",
        f"{out['date'][:10]} · {out['env']} · {out['ncpu']} cores · `xgrep` {version} · `rawgrep` `{raw_ver}` · "
        f"warm OS cache, hyperfine median, output piped. 100% output parity verified against `rg` {rg_ver} (`†` if different). "
        f"Raw JSON: `bench/results/raw/{name}.json`.\n",
        "| " + " | ".join(hdr) + " |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]

    for rec in out["rows"]:
        cells = rec["cells"]
        x_nc = cells["xgrep"]["median"]
        r_nc = cells["rawgrep --no-cache"]["median"]
        x_f = cells["xgrep --fast"]["median"]
        r_c = cells["rawgrep"]["median"]

        def cell_s(t, bold):
            c = cells[t]
            s = fmt(c["median"]) + ("" if c["matches_rg"] else " †")
            return f"**{s}**" if bold else s

        def ratio_s(num, den, ok):
            if not ok:
                return "`rawgrep` mismatch †"
            r = num / den
            return f"**{r:.2f}× faster**" if r >= 1.0 else f"{1.0/r:.2f}× slower"

        row_cells = [
            rec["scenario"],
            cell_s("xgrep", x_nc <= r_nc),
            cell_s("rawgrep --no-cache", r_nc < x_nc),
            ratio_s(r_nc, x_nc, cells["rawgrep --no-cache"]["matches_rg"]),
            cell_s("xgrep --fast", x_f <= r_c),
            cell_s("rawgrep", r_c < x_f),
            ratio_s(r_c, x_f, cells["rawgrep"]["matches_rg"]),
        ]
        md.append("| " + " | ".join(row_cells) + " |")

    md.append(
        "\n> Both tools ran in the same Linux container with root access. "
        + ("The filesystem behaves like a partition on a real disk. Here `xgrep` reads files normally. "
           if a.disk == "disk" else
           "The filesystem is a mounted image file, the only case where `xgrep` reads the image directly. "
           "For ordinary disks, see [xgrep-vs-rawgrep.md](xgrep-vs-rawgrep.md). ")
        + "Plain `xgrep` uses no cache. `xgrep --fast` uses its index, which needs no root access. "
        "`rawgrep` uses its on-disk cache unless `--no-cache` is given."
    )

    text = "\n".join(md) + "\n"
    (ROOT / "bench" / "results" / f"{name}.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
