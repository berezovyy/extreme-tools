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


def load(tool):
    """Speedups of the no-cache x tool: vs its standard tool and vs the fastest rival, per scenario."""
    std, fastest = [], []
    for row in json.loads((RAW / f"{tool}.json").read_text())["rows"]:
        cells = row["cells"]
        mine = cells.get(tool) or cells[f"{tool} (zero-cache)"]
        rivals = {k: c["median"] for k, c in cells.items()
                  if k.split()[0] != tool and "median" in c and c.get("matches_ref", c.get("matches_rg", True))}
        if STANDARD[tool][0] in rivals:
            std.append(rivals[STANDARD[tool][0]] / mine["median"])
        fastest.append(min(rivals.values()) / mine["median"])
    return std, fastest


def num(x):
    return f"{x:.0f}×" if x >= 10 else f"{x:.1f}×"


data = {t: load(t) for t in STANDARD}
order = sorted(data, key=lambda t: -geomean(data[t][0]))

W, LEFT, RIGHT, TOP, STEP, BAR = 860, 170, 70, 74, 32, 18
top_value = geomean(data[order[0]][0])
for theme, (ink, muted, blue) in THEMES.items():
    h = TOP + STEP * len(order) + 8
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" width="{W}" height="{h}" role="img" '
         f'aria-label="Average speedup of each eXtreme tool over the standard tool" '
         f'font-family="system-ui,-apple-system,Segoe UI,Helvetica,Arial,sans-serif">',
         f'<text x="0" y="22" font-size="18" font-weight="600" fill="{ink}">Times faster than the standard tool</text>',
         f'<text x="0" y="46" font-size="13" fill="{muted}">Geometric mean of all benchmark scenarios, with no cache or index. Apple M5 Pro, macOS.</text>']
    for i, t in enumerate(order):
        v = geomean(data[t][0])
        y, w = TOP + i * STEP, max(5, (W - LEFT - RIGHT) * v / top_value)
        mid = y + BAR / 2 + 5
        s.append(f'<text x="0" y="{mid}" font-size="14" font-weight="600" fill="{ink}">{t}</text>'
                 f'<text x="56" y="{mid}" font-size="13" fill="{muted}">vs {STANDARD[t][1]}</text>'
                 f'<path d="M{LEFT} {y}h{w - 4:.1f}a4 4 0 0 1 4 4v{BAR - 8}a4 4 0 0 1 -4 4h-{w - 4:.1f}z" fill="{blue}"/>'
                 f'<text x="{LEFT + w + 8:.1f}" y="{mid}" font-size="14" font-weight="600" fill="{ink}">{num(v)}</text>')
    (ROOT / "assets" / f"speed-{theme}.svg").write_text("\n".join(s) + "\n</svg>\n")

total = sum(len(f) for _, f in data.values())
wins = sum(x >= 1 for _, f in data.values() for x in f)
print(f"fastest in {wins} of {total} scenarios\n")
print("| Tool | Standard tool | Average speedup | Range | vs fastest rival |\n|---|---|---:|---:|---:|")
for t in order:
    s, f = data[t]
    print(f"| `{t}` | {STANDARD[t][1]} | **{num(geomean(s))}** | {num(min(s))} – {num(max(s))} | {num(geomean(f))} |")
