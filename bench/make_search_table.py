"""Render the README's benchmark timings for wide and narrow screens."""

from decimal import Decimal
from html import escape
from itertools import groupby
from math import log
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THEMES = {
    # Background, foreground, secondary text, rules, winner text, timing gradient.
    "dark": ("#101318", "#e3e5ee", "#939ab1", "#586079", "#84e5a1",
             ("#84e5a1", "#c5d786", "#ffd379", "#ff9a69", "#ff737e")),
    "light": ("#f7f8fa", "#232839", "#626778", "#989dac", "#006637",
              ("#137347", "#587412", "#8b6000", "#a84809", "#c62e41")),
}
GROUPS = {
    "Linux kernel (97k files)": "Linux kernel · 97k files",
    "1.5 GB file": "Single file · 1.5 GB",
    "650 MB Ukrainian": "Ukrainian text · 650 MB",
}
TITLES = {
    "xgrep": "search benchmarks",
    "xgrep-repository": "repository searches",
    "blood": "Blood comparisons",
    "xfd": "file search",
    "xdu": "disk usage",
    "xjq": "JSON queries",
    "xawk": "AWK processing",
    "xloc": "line counts",
    "xsed": "text · 59 MB log",
    "xsort": "sorting",
    "xcsv": "CSV processing",
    "xyq": "YAML queries",
}


def milliseconds(cell):
    if cell == "—":
        return cell
    number, unit = cell.strip("*").split()
    if unit == "s":
        return f"{Decimal(number) * 1000:,.0f}"
    if unit != "ms":
        raise ValueError(f"Unknown unit: {unit}")
    return number


def read_table(prefix):
    heading = "### Repository searches" if prefix == "xgrep-repository" else "## " + prefix
    if prefix == "blood":
        heading = "## Blood"
    section = (ROOT / "bench/timings.md").read_text().split(heading + "\n")[1].split("\n#")[0]
    header, _, *data = [[cell.strip().replace("`", "") for cell in line.split("|")[1:-1]]
                        for line in section.splitlines() if line.startswith("|")]
    rows = []
    for scenario, *cells in data:
        group, query = None, scenario
        if prefix == "xgrep-repository":
            query = (scenario.replace("Files with matches", "Files")
                     .replace("Count matches", "Count")
                     .replace("40 compressed files", "40 files")
                     .replace(" (", " ").removesuffix(")"))
        elif prefix == "xgrep":
            source, query = scenario.split(" · ")
            group = GROUPS[source]
            query = query.replace("five-way alternation -c", "-c 5-way alternation")
        elif prefix == "blood":
            group, numbers, units = zip(*(cell.rsplit(" ", 2) for cell in cells))
            cells = [f"{n} {u}" for n, u in zip(numbers, units)]
        labels = [milliseconds(cell) for cell in cells]
        times = [None if label == "—" else float(label.replace(",", "")) for label in labels]
        # Use the marked winner when two medians round to the same time.
        winners = [i for i, cell in enumerate(cells) if cell.startswith("**")]
        if (len(times) != len(header) - 1 or len(winners) != 1
                or times[winners[0]] != min(t for t in times if t is not None)):
            raise ValueError(f"Check timings and bold winners for {scenario}")
        rows.append((group, query, labels, times, winners[0]))
    return header[1:], rows


def timing_color(value, times, palette):
    # Use a log scale per row so a single very slow result doesn't flatten the rest.
    if min(times) == max(times):
        return palette[0]
    position = log(value / min(times)) / log(max(times) / min(times)) * (len(palette) - 1)
    index = min(int(position), len(palette) - 2)
    left, right = palette[index:index + 2]
    fraction = position - index
    channels = []
    for i in (1, 3, 5):
        start, end = int(left[i:i+2], 16), int(right[i:i+2], 16)
        channels.append(round(start + (end - start) * fraction))
    return "#" + bytes(channels).hex()


def render(tools, rows, theme, mobile, prefix, title=None):
    bg, ink, muted, rule, winner_text, palette = THEMES[theme]
    custom = title is not None
    title = title or TITLES[prefix]
    primary = "" if prefix == "blood" else prefix.split("-")[0]
    if custom and prefix != "blood":
        primary = tools[0].split()[0]
    task = "search" if primary == "xgrep" else "task"
    search = prefix == "xgrep" and not custom
    per_column = (len(tools) + 1) // 2
    blood = prefix == "blood"
    stacked = mobile and not blood
    if blood:
        groups = sum(1 for _ in groupby(rows, key=lambda row: row[0]))
        width = 510 if mobile else 1120
        height = 90 + 55 * groups + len(rows) * (62 if mobile else 37)
    elif search:
        width, height = (510, 960) if mobile else (1120, 484)
    elif mobile:
        width, height = 510, 68 + len(rows) * (43 + 30 * per_column)
    else:
        width, height = 1120, 145 + len(rows) * 37
    if custom and stacked:
        width = 610 if max(map(len, tools)) > 15 else 546
    size = 18 if mobile else 21
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" role="img" aria-labelledby="title desc" '
        'font-family="SFMono-Regular,Menlo,Consolas,monospace">',
        f'<title id="title">{(primary + " " + title).strip()} in milliseconds</title>',
        f'<desc id="desc">Brackets mark the fastest time for each {task}. Slower times '
        f'progress from green to amber to red on a logarithmic scale per {task}.</desc>',
    ]

    def text(x, y, label, color=ink, weight=400, anchor="start", font=size):
        svg.append(f'<text x="{x}" y="{y}" fill="{color}" font-weight="{weight}" '
                   f'text-anchor="{anchor}" font-size="{font}">{escape(label, quote=False)}</text>')

    def rect(x, y, w, h, color):
        svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}"/>')

    def tool(x, y, name):
        font = 18 if mobile else 20
        if mobile and len(name) > 12:
            font = 16
        text(x, y, name, ink, 700, "start" if mobile else "middle", font)
        if name.split()[0] == primary:
            length = round(len(name) * font * 0.6)
            rect(x if mobile else x - length // 2, y + 6, length, 2, ink)

    rect(0, 0, width, height, bg)
    text(20 if mobile else 27, 40, ">", muted, 700)
    text(43 if mobile else 54, 40, title, ink, 700)
    text(width - 24, 40, "ms · lower is better" if mobile else "milliseconds · lower is better",
         muted, 400, "end", 17 if mobile else 19)
    rect(20, 60, width - 40, 1, rule)
    if blood:
        centers = [100, 275, 425] if mobile else [505, 745, 980]
    elif search:
        centers = [377, 530, 687, 799, 914, 1034]
    elif prefix == "xgrep-repository" and not custom:
        centers = [413, 607, 810, 1005]
    elif custom and len(tools) == 6 and tools[1] == "xgrep --fast":
        centers = [425, 562, 696, 803, 916, 1042]
    elif custom and "rawgrep --no-cache" in tools:
        centers = [430, 638, 870, 1035]
    elif custom and len(tools) == 7:
        centers = [465, 590, 684, 778, 872, 966, 1060]
    elif "--no-cache" in tools[0] and len(tools) > 2:
        centers = [465] + [round(610 + i * 440 / (len(tools) - 2)) for i in range(len(tools) - 1)]
    else:
        centers = [round(365 + (i + 0.5) * 740 / len(tools)) for i in range(len(tools))]
    if not mobile and not blood:
        text(28, 98, task.title(), ink, 700)
        for x, name in zip(centers, tools):
            tool(x, 98, name)

    previous = None
    y = 60 if mobile or blood else (101 if search else 110)
    for group, query, labels, times, winner in rows:
        measured = [t for t in times if t is not None]
        if blood and group != previous:
            if previous:
                rect(20, y + 18, width - 40, 1, rule)
            y += 55
            if not mobile:
                text(28, y, "Task", muted, 700)
            for x, name in zip(centers, group):
                text(x, y, name, ink, 700, "middle")
            length = round(len(group[0]) * size * 0.6)
            rect(centers[0] - length // 2, y + 6, length, 2, ink)
            previous = group
        elif group != previous:
            y += 38 if mobile else 43
            text(20 if mobile else 28, y, "# " + group, muted, 500, font=18 if mobile else 19)
            svg.append(f'<path d="M{320 if mobile else 355} {y-6}H{width-24}" '
                       f'stroke="{rule}" stroke-dasharray="10 4"/>')
            previous = group
        if stacked and not search and y > 60:
            rect(20, y + 10, width - 40, 1, rule)
            y += 39
        else:
            y += 32 if mobile else 37
        text(20 if mobile else 28, y, query, weight=700 if stacked else 400,
             font=min(19, 530 // len(query)) if not search and not mobile else size)
        if mobile and blood:
            y += 30
        if not mobile:
            text(305 if search else 358, y, "|", rule, 400, "middle")
        for i, (label, value) in enumerate(zip(labels, times)):
            x, baseline = centers[i], y
            if stacked:
                spacing = (width - 14) // 2
                column = 20 + (i // per_column) * spacing
                baseline += 30 * (1 + i % per_column)
                tool(column, baseline, tools[i])
                x = column + spacing - 65
            font = 19 if custom and not mobile and len(tools) == 7 else size
            if value is None:
                text(x, baseline, label, muted, 400, "middle", font)
            elif i == winner:
                text(x, baseline, f"[{label}]", winner_text, 700, "middle", font)
            else:
                text(x, baseline, label, timing_color(value, measured, palette), 500, "middle", font)
        if stacked:
            y += 30 * per_column + 4
    return "\n".join(svg + ["</svg>", ""])


if __name__ == "__main__":
    for prefix in TITLES:
        tools, rows = read_table(prefix)
        for theme in THEMES:
            for mobile in (False, True):
                name = f"{prefix}-{'mobile-' if mobile else ''}{theme}.svg"
                svg = render(tools, rows, theme, mobile, prefix)
                (ROOT / "assets" / name).write_text(svg)
