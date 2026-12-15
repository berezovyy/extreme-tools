#!/usr/bin/env python3
"""Draw assets/speed-{light,dark}.svg and print the README summary table from bench/results/raw."""
import json, math
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "bench" / "results" / "raw"
STANDARD = {"xgrep": ("rg", "ripgrep"), "xfd": ("fd", "fd"), "xdu": ("dust", "dust"), "xjq": ("jq", "jq"),
            "xawk": ("gawk", "gawk"), "xloc": ("tokei", "tokei"), "xsed": ("gsed", "GNU sed"),
            "xsort": ("gsort", "GNU sort"), "xcsv": ("qsv", "qsv"), "xyq": ("yq", "yq")}
THEMES = {"light": ("#191919", "#666666", "#257de0"), "dark": ("#efefef", "#9c9c9c", "#338ced")}


def geomean(v):
    return math.exp(sum(map(math.log, v)) / len(v))


def load(tool, mode=None):
    """Speedups of the selected mode: vs its standard tool and vs the fastest rival, per scenario."""
    std, fastest = [], []
    for row in json.loads((RAW / f"{tool}.json").read_text())["rows"]:
        cells = row["cells"]
        mine = cells[mode] if mode else cells.get(tool) or cells[f"{tool} (zero-cache)"]
        rivals = {k: c["median"] for k, c in cells.items()
                  if k.split()[0] != tool and "median" in c and c.get("matches_ref", c.get("matches_rg", True))}
        if STANDARD[tool][0] in rivals:
            std.append(rivals[STANDARD[tool][0]] / mine["median"])
        fastest.append(min(rivals.values()) / mine["median"])
    return std, fastest


def num(x):
    return f"{x:.0f}×" if x >= 10 else f"{x:.1f}×"


data = {t: load(t) for t in STANDARD}
# The indexed row reuses the same eight searches. Count each scenario only once.
total = sum(len(f) for _, f in data.values())
wins = sum(x >= 1 for _, f in data.values() for x in f)
search = ["xgrep", "xgrep --fast"]
data["xgrep --fast"] = load("xgrep", "xgrep --fast")
order = search + sorted(data.keys() - set(search), key=lambda t: -geomean(data[t][0]))

def average(t):
    v = geomean(data[t][0])
    return f"{v:.1f}×" if t == "xgrep --fast" else num(v)


W, LEFT, RIGHT, TOP, STEP, BAR = 860, 236, 70, 78, 34, 18
top_value = max(geomean(std) for std, _ in data.values())
for theme, (ink, muted, blue) in THEMES.items():
    accent = "#00836b" if theme == "light" else "#42d8b5"
    h = TOP + STEP * len(order) + 22
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" width="{W}" height="{h}" role="img" '
         f'aria-label="Average speedup of each eXtreme tool over the standard tool" '
         f'font-family="system-ui,-apple-system,Segoe UI,Helvetica,Arial,sans-serif">',
         f'<text x="0" y="22" font-size="18" font-weight="600" fill="{ink}">Average speedup on macOS · Apple M5 Pro</text>',
         f'<text x="0" y="46" font-size="13" fill="{muted}">Geometric means across each tool’s scenarios. Only xgrep --fast uses an index.</text>']
    for i, t in enumerate(order):
        v = geomean(data[t][0])
        color = accent if t == "xgrep --fast" else blue
        y, w = TOP + i * STEP + (16 if i >= 2 else 0), max(5, (W - LEFT - RIGHT) * v / top_value)
        mid = y + BAR / 2 + 5
        if i == 2:
            s.append(f'<path d="M0 {y - 16}H{W}" stroke="{muted}" opacity=".3"/>')
        s.append(f'<text x="0" y="{mid}" font-size="14" font-weight="600" fill="{ink}">{t}</text>'
                 f'<text x="130" y="{mid}" font-size="13" fill="{muted}">vs {STANDARD[t.split()[0]][1]}</text>'
                 f'<path d="M{LEFT} {y}h{w - 4:.1f}a4 4 0 0 1 4 4v{BAR - 8}a4 4 0 0 1 -4 4h-{w - 4:.1f}z" fill="{color}"/>'
                 f'<text x="{LEFT + w + 8:.1f}" y="{mid}" font-size="14" font-weight="600" fill="{ink}">{average(t)}</text>')
    (ROOT / "assets" / f"speed-{theme}.svg").write_text("\n".join(s) + "\n</svg>\n")

print(f"fastest in {wins} of {total} scenarios\n")
print("| Tool | Standard tool | Average speedup | Range | vs fastest rival |\n|---|---|---:|---:|---:|")
for t in order:
    s, f = data[t]
    print(f"| `{t}` | {STANDARD[t.split()[0]][1]} | **{average(t)}** | {num(min(s))} – {num(max(s))} | {num(geomean(f))} |")
