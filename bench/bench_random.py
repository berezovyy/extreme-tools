#!/usr/bin/env python3
"""Compare the tools on random data generated on the spot, with a new seed every run.

    python3 -I bench/bench_random.py              # new random seed
    python3 -I bench/bench_random.py --seed 42    # repeat a run

Nothing here can be cached or tuned for: field order, optional keys, words and numbers change
every time. Needs about 1.7 GB of temporary disk space. Outputs are compared byte for byte, or
as sorted lines where the order is not defined (awk's "for (k in a)").
"""
import argparse, json, os, random, shutil, statistics, subprocess, tempfile, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENV = dict(os.environ, LC_ALL="C", QSV_STATSCACHE_MODE="none")
RUNS = 7


def find(name):
    for d in (os.environ.get("XTOOLS_BIN"), ROOT / "bin", ROOT / "bench" / "rivals" / "bin"):
        if d and (Path(d) / name).exists():
            return str(Path(d) / name)
    p = shutil.which(name)
    if not p:
        raise SystemExit(f"{name} not found. Run ./install.sh and bench/install-rivals.sh first.")
    return p


def generate(d, r):
    def word(n):
        return "".join(r.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(n))

    vocab = [word(r.randint(2, 11)) for _ in range(20000)]
    w = lambda: r.choice(vocab)
    with open(d / "data.ndjson", "w") as f:
        for _ in range(160_000):
            o = [("lvl", r.choice("abc")), ("code", r.randint(100, 599)), ("t", f'{w()} "q" é {w()}'),
                 ("usr", {"nm": w(), "x": [r.randint(0, 9) for _ in range(r.randint(0, 4))]})]
            if r.random() < 0.4:
                o.append(("opt", None))
            r.shuffle(o)
            f.write(json.dumps(dict(o)) + "\n")
    with open(d / "text.txt", "w") as f:
        for _ in range(700_000):
            f.write(" ".join(w() for _ in range(r.randint(1, 14))) + f" {r.randint(0, 10**6)}\n")
    with open(d / "data.csv", "w") as f:
        f.write("id,nm,amt,note\n")
        for i in range(400_000):
            f.write(f'{i},{w()},{r.random() * 1e4:.3f},"{w()}, ""{w()}"""\n')
    with open(d / "data.yaml", "w") as f:
        for i in range(6000):
            f.write(f"kind: {r.choice(['Aa', 'Bb', 'Cc'])}\nmeta:\n  name: {w()}-{i}\n  tags: [{w()}, {w()}]\nn: {i}\n---\n")
    needle, block = word(14), (d / "text.txt").read_bytes()
    with open(d / "big.txt", "wb") as f:
        while f.tell() < 1.5e9:
            f.write(block)
            if r.random() < 0.7:
                f.write(needle.encode() + b" here\n")
    return needle, w()


def run(argv):
    times = []
    for _ in range(RUNS):
        t = time.perf_counter()
        out = subprocess.run(argv, capture_output=True, env=ENV).stdout
        times.append(time.perf_counter() - t)
    return statistics.median(times), out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=random.SystemRandom().randrange(10**9))
    seed = ap.parse_args().seed
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        needle, word = generate(d, random.Random(seed))
        nd, tx, cs, ym, big = (str(d / n) for n in ("data.ndjson", "text.txt", "data.csv", "data.yaml", "big.txt"))
        rx = f"[a-z]+ {word} [0-9]{{5}}$"
        sel = "select(.code>=400)|[.usr.nm,.t]"
        grp = "group_by(.lvl)|map({k:.[0].lvl,n:length,s:(map(.code)|add)})"
        agg = "{s[length($1)]+=$NF} END{for(k in s) print k,s[k]}"
        tests = [
            ("1.5 GB text: count a random word", "xgrep", "rg", ["-c", needle, big]),
            ("1.5 GB text: count a random regex", "xgrep", "rg", ["-c", rx, big]),
            ("NDJSON: filter and project", "xjq", "jq", ["-c", sel, nd]),
            ("NDJSON: group and sum", "xjq", "jq", ["-s", "-c", grp, nd]),
            ("Text: sum grouped by word length", "xawk", "gawk", [agg, tx]),
            ("Text: print field 2", "xawk", "gawk", ["{print $2}", tx]),
            ("Text: regex replace", "xsed", "gsed", ["-E", "s/[0-9]{4}/<&>/g", tx]),
            ("Text: sort", "xsort", "gsort", [tx]),
            ("Text: sort by field 2, unique", "xsort", "gsort", ["-k2,2r", "-u", tx]),
            ("CSV: select 2 columns", "xcsv", "qsv", ["select", "nm,note", cs]),
            ("CSV: count rows", "xcsv", "qsv", ["count", cs]),
            ("YAML: read a nested key", "xyq", "yq", [".meta.name", ym]),
        ]
        print(f"seed {seed}\n\n| Task | eXtreme | Standard tool | Speedup | Same output |\n|---|---:|---:|---:|:---:|")
        for label, x, ref, args in tests:
            (tx_, ox), (tr_, orf) = run([find(x)] + args), run([find(ref)] + args)
            same = ox == orf or sorted(ox.splitlines()) == sorted(orf.splitlines())
            print(f"| {label} | `{x}` {tx_ * 1e3:.1f} ms | `{ref}` {tr_ * 1e3:.0f} ms | **{tr_ / tx_:.1f}×** | {'yes' if same else 'NO'} |", flush=True)


if __name__ == "__main__":
    main()
