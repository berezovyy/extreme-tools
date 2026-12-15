#!/usr/bin/env python3
"""Supplement the main suite with Blood-style workloads on our local corpora."""
import argparse
import hashlib
import json
import os
import platform
import subprocess
import tempfile
import time
from datetime import datetime
from pathlib import Path
from statistics import median

HERE = Path(os.environ.get("XTOOLS_BENCH_HOME", Path(__file__).resolve().parents[1])) / "bench"
C = HERE / "corpora"
BIN = Path(os.environ.get("XTOOLS_BIN", HERE.parent / "bin")).resolve()
RIVALS = HERE / "rivals/bin"
ROUNDS = 7


def command(tool, args):
    name, *flags = tool.split()
    if name in ("grep", "awk", "du"):
        path = Path("/usr/bin") / name
    else:
        path = (BIN if name.startswith("x") else RIVALS) / name
    return [str(path), *flags, *args]


def signature(data, mode):
    if mode in ("lines", "counts"):
        lines = (line.removeprefix(b"./") for line in data.splitlines())
        data = b"\n".join(sorted(line for line in lines if mode != "counts" or not line.endswith(b":0")))
    return hashlib.sha256(data).hexdigest()


def measure(label, cwd, commands, ref, env, mode="lines"):
    cells = {}
    hashes = {}
    tools = list(commands)
    for i in range(-1, ROUNDS):
        for tool in tools:
            if i >= 0 and tool not in hashes:
                continue
            argv = command(tool, commands[tool])
            start = time.perf_counter()
            run = subprocess.run(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                                 capture_output=True, timeout=20)
            elapsed = time.perf_counter() - start
            digest = signature(run.stdout, mode)
            if i == -1:
                cells[tool] = {"argv": [Path(argv[0]).name, *argv[1:]], "times": []}
            if run.returncode or (not run.stdout and "-e" not in argv) or digest != hashes.get(tool, digest):
                cells[tool]["error"] = f"exit {run.returncode}, empty or inconsistent output"
                hashes.pop(tool, None)
            else:
                hashes[tool] = digest
                if i >= 0:
                    cells[tool]["times"].append(elapsed)
        if i >= 0:
            tools = tools[1:] + tools[:1]
    if ref not in hashes:
        raise ValueError(f"{label}: reference failed")
    for tool, cell in cells.items():
        if hashes.get(tool) == hashes[ref]:
            cell["median"] = median(cell["times"])
        else:
            cell.setdefault("error", "output differs")
    print(label, {t: round(c["median"] * 1000, 2) if "median" in c else c["error"]
                  for t, c in cells.items()}, flush=True)
    return {"scenario": label, "input": cwd.name, "reference": ref,
            "check": mode, "sha256": hashes[ref], "cells": cells}


def collect(tmp, measure=measure, selected=None):
    env = {"HOME": str(tmp), "PATH": os.environ["PATH"], "LC_ALL": "en_US.UTF-8"}
    compressed = tmp / "zstd"
    paths = []
    if selected is None or "xgrep" in selected:
        compressed.mkdir()
        listing = subprocess.check_output(command("rg", ["--files", "-0"]), cwd=C / "repo", env=env)
        paths = [C / "repo" / os.fsdecode(p) for p in listing.split(b"\0") if p]
        files = [p for p in paths if p.suffix == ".rs"]
        for i, path in enumerate(sorted(files, key=lambda p: (-p.stat().st_size, str(p)))[:40]):
            subprocess.run(["zstd", "-q", "-19", path, "-o", compressed / f"{i}.rs.zst"], check=True)
    rows = []
    for label, args, grep in [
        ("Literal fn", ["fn "], ["-rI", "fn ", "."]),
        ("Files with fn", ["-l", "fn"], ["-rlI", "fn", "."]),
        ("Count fn per file", ["-c", "fn"], ["-rcI", "fn", "."]),
        ("Three alternatives", ["fn |struct |enum "], ["-rIE", "fn |struct |enum ", "."]),
        ("List files", ["--files"], None),
        ("40 Zstandard files", ["-z", "fn "], None),
        ("Lookbehind", ["-P", r"(?<=fn )\w+"], None),
        ("Lookahead", ["-P", r"\w+(?=\(mut )"], None),
        ("Backreference", ["-P", r"(\w+) == \1"], None),
    ]:
        commands = dict.fromkeys(["xgrep", "xgrep --fast", "rg", "bgrep"], args)
        if "-z" in args:
            rows.append(measure(label, compressed, commands, "rg", env))
            continue
        mode = "counts" if "-c" in args else "lines"
        if grep:
            commands["grep"] = ["--exclude-dir=.[a-zA-Z]*", "--exclude=.[a-zA-Z]*", *grep]
        rows.append(measure(label, C / "repo", commands, "rg", env, mode))
    for label, cwd, args in [
        ("Unrestricted", C / "linux", ["-u", "", "."]),
        ("JPEG extension (no matches)", C / "linux", ["-H", "-I", "-e", "jpg", "."]),
        ("Empty files", C / "linux", ["-t", "f", "-t", "e", "."]),
    ]:
        commands = dict.fromkeys(["xfd --no-cache", "xfd", "fd", "bfd"], args)
        rows.append(measure(label, cwd, commands, "fd", env))
    for label, args in [
        ("Sorted keys", ["-S", "-r", ".user.name", "access_23mb.ndjson"]),
        ("From entries", ["-c", "from_entries", "entries_5k.json"]),
    ]:
        commands = dict.fromkeys(["xjq", "jq", "bjq", "jaq"], args)
        rows.append(measure(label, C / "jq", commands, "jq", env, "bytes"))
    commands = dict.fromkeys(["xawk", "awk", "bawk", "mawk", "gawk"],
                             ['index($0, "ERROR")', "log_55mb.txt"])
    rows.append(measure("Literal filter", C / "awk", commands, "awk", env, "bytes"))
    return {"date": datetime.now().isoformat(timespec="seconds"), "os": platform.mac_ver()[0],
            "repo_files": len(paths), "rows": rows}


def pairs(tmp, callback=None):
    """Compare direct and equivalent tasks without indexes or snapshots."""
    env = {"HOME": str(tmp), "PATH": os.environ["PATH"], "LC_ALL": "C",
           "QSV_STATSCACHE_MODE": "none"}
    rows = []

    def add(label, folder, tools, args, mode="bytes"):
        if isinstance(args, list):
            commands = dict.fromkeys(tools, args)
        else:
            commands = dict(zip(tools, args, strict=True))
        rows.append((callback or measure)(label, C / folder, commands, tools[-1], env, mode))

    for label, args, mode in [
        ("Literal fn", ["fn "], "lines"),
        ("Files with fn", ["-l", "fn"], "lines"),
        ("Count fn per file", ["-c", "fn"], "counts"),
        ("List files", ["--files"], "lines"),
    ]:
        add(label, "repo", ("xgrep", "bgrep", "rg"), args, mode)
    for label, args in [
        ("List entries", ["", "."]),
        ("Symlinks", ["-H", "-I", "-t", "l", "."]),
        ("Empty files", ["-t", "f", "-t", "e", "."]),
    ]:
        add(label, "linux", ("xfd --no-cache", "bfd", "fd"), args, "lines")
    for folder in ("repo", "linux"):
        add("Allocated KiB", folder, ("xdu --no-cache", "bdu", "du"), ["-sk", "."])
    for label, args in [
        ("Extract names", ["-r", ".user.name"]),
        ("Filter and project", ["-c", "select(.status >= 400) | {id: .user.id, path, ms}"]),
        ("Compact JSON", ["-c", "."]),
    ]:
        add(label, "jq", ("xjq", "bjq", "jq"), [*args, "access_23mb.ndjson"])
    log, csv = "log_55mb.txt", "data_30mb.csv"
    for label, args in [
        ("Sum column 3", ["-F,", "{ s += $3 } END { print s }", csv]),
        ("Print first field", ["{ print $1 }", log]),
        ("Filter errors and warnings", ["/ERROR|WARN/", log]),
    ]:
        add(label, "awk", ("xawk", "bawk", "awk"), args)
    for label, sed, awk in [
        ("Replace HTTP with HTTPS", "s/http/https/g", '{ gsub(/http/, "https"); print }'),
        ("Replace first GET", "s/GET/POST/", '{ sub(/GET/, "POST"); print }'),
    ]:
        add(label, "awk", ("xsed", "bawk", "gsed"), ([sed, log], [awk, log], [sed, log]))
    add("Print API v2 lines", "awk", ("xsed", "bgrep", "gsed"),
        (["-n", r"/\/api\/v2\//p", log], ["-F", "/api/v2/", log], ["-n", r"/\/api\/v2\//p", log]))
    for label, args, program in [
        ("Count plain rows", ["count", "-n"], "END { print NR }"),
        ("Select columns 1, 3, 4", ["select", "-n", "1,3,4"], 'BEGIN { OFS="," } { print $1,$3,$4 }'),
    ]:
        add(label, "awk", ("xcsv", "bawk", "qsv"), ([*args, csv], ["-F,", program, csv], [*args, csv]))
    if callback is not None:
        return
    versions = {}
    for tool in sorted({t.split()[0] for row in rows for t in row["cells"]} - {"du", "awk"}):
        argv = command(tool, ["--version"])
        version = subprocess.check_output(argv, env=env, text=True).splitlines()[0]
        versions[tool] = version.replace(argv[0], tool).split(";", 1)[0]
    return {"date": datetime.now().isoformat(timespec="seconds"), "os": platform.mac_ver()[0],
            "versions": versions, "rounds": ROUNDS, "rows": rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pairs", action="store_true", help="run direct Blood comparisons")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as work:
        result = pairs(Path(work)) if args.pairs else collect(Path(work))
    name = "blood-pairs.json" if args.pairs else "blood.json"
    (HERE / "results/raw" / name).write_text(json.dumps(result, indent=1) + "\n")
