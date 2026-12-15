"""Render a standalone benchmark README exclusively from saved measurements."""
import json
import re
import shutil
from pathlib import Path
from statistics import median

from make_search_table import ROOT, TITLES, THEMES, render

TITLES_RUN = {**TITLES, 'repo': 'Repository searches',
              'zstd': 'Compressed search', 'pcre': '1 GiB PCRE2', 'listing': 'File listing',
              'xfd-extra': 'File filters', 'xjq-extra': 'JSON operations', 'xawk-extra': 'Literal filter',
              'filters': 'AWK filters', 'discovery': 'File discovery',
              'rawgrep-disk': 'Linux partition', 'rawgrep-image': 'Linux loopback'}


def display(tool):
    return tool.replace(' (zero-cache)', ' --no-cache').replace(' (snap)', '').replace(' (macOS)', '')


def short(label):
    source, _, task = label.replace('`', '').rpartition(' — ')
    task = task.replace('filter + project select(.status>=400)', 'Project status >= 400')
    if task.startswith('backref s/'):
        return 'Backreference replacement'
    if task.startswith('index(') and 'c++' in task:
        return 'Count ERROR lines'
    if source.startswith('Repo'):
        return 'Rust · ' + task
    if '750k' in source:
        return task + ' · 750k'
    if '8.4 MB' in source:
        return '8.4 MB · deployments'
    return task


def milliseconds(value):
    if value is None:
        return '—'
    ms = value * 1000
    return f'{ms:,.0f}' if ms >= 1000 else f'{ms:.2f}'


def read_run(folder):
    data = json.loads((folder / 'run.json').read_text())
    # Older runs also contain searches over exported or synthetic source trees.
    retired = {'export', 'linux-nogit', 'chromium-500k'}
    data['rows'] = [row for row in data['rows'] if row.get('input') not in retired]
    for key in retired:
        data.get('inputs', {}).pop(key, None)
    for row in data['rows']:
        row['scenario'] = (row['scenario'].replace('Git repo (97k files)', 'Linux kernel (97k files)')
                           .replace('gitignore walk (default)', 'default traversal')
                           .replace('(gitignore)', '(default exclusions)'))
    return data


def generate(folder):
    data = read_run(folder)
    assets = folder / 'assets'
    assets.mkdir(exist_ok=True)
    for variant in ('dark', 'light', 'mobile-dark', 'mobile-light'):
        (assets / f'export-{variant}.svg').unlink(missing_ok=True)
    groups = {}
    errors = []
    for row in data['rows']:
        groups.setdefault(row['group'], []).append(row)
        for tool, cell in row['cells'].items():
            if 'error' in cell:
                errors.append(f"- {row['scenario']} · {tool} · {cell['error']}")
            elif len(cell['times']) != data['runs'] or median(cell['times']) != cell['median']:
                raise ValueError(f"Inconsistent samples: {row['scenario']} / {tool}")
    summary = 'Complete' if data['complete'] and not errors else '**Partial run**'
    if data['runs'] < 7:
        summary += ' · quick check'
    lines = ['## Benchmarks', '', f"{summary} · {data['date'][:10]} · {data['machine']} · {data['os']} · {data['cores']} CPUs",
             '', f"{data['runs']} timed runs after warm-up · median milliseconds · [commands, checks and samples](run.json)",
             '', 'Brackets mark the lowest time. A dash means unavailable or excluded. Checks vary by task. '
             'A nonempty check confirms successful output only.', '']
    if errors:
        lines += ['<details>', f'<summary>{len(errors)} excluded measurements</summary>', '', *errors, '', '</details>', '']
    sections = []
    nav = {}
    order = ['xgrep', 'repo', 'zstd', 'listing', 'pcre', 'rawgrep-disk', 'rawgrep-image',
             'xfd', 'discovery', 'xfd-extra', 'xdu', 'xjq', 'xjq-extra', 'xawk', 'filters', 'xawk-extra',
             'xloc', 'xsed', 'xsort', 'xcsv', 'xyq', 'blood']
    for key in sorted(groups, key=order.index):
        rows = groups[key]
        if not re.fullmatch('[a-z0-9-]+', key):
            raise ValueError(key)
        title = TITLES_RUN.get(key, key.replace('-', ' '))
        tools = list(dict.fromkeys(t for row in rows for t in row['cells']))
        blood = key == 'blood'
        primary = 'Blood' if blood else 'rawgrep' if key.startswith('rawgrep-') else tools[0].split()[0]
        nav.setdefault(primary, f'[{primary}](#{key})')
        headers = ['eXtreme', 'Blood', 'Reference'] if blood else list(map(display, tools))
        chart, table = [], ['| Task | ' + ' | '.join(headers) + ' |', '|---|' + '---:|' * len(headers)]
        for row in rows:
            names = list(row['cells']) if blood else tools
            cells = [row['cells'].get(t, {}) for t in names]
            values = [c.get('median') if 'error' not in c else None for c in cells]
            valid = [i for i,v in enumerate(values) if v is not None]
            winner = min(valid, key=values.__getitem__) if len(valid) > 1 else None
            labels = [milliseconds(v) for v in values]
            chart.append((names if blood else None, short(row['scenario']), labels, values, winner))
            cols = []
            for i,label in enumerate(labels):
                entry = f'**{label}**' if winner == i else label
                cols.append(f'`{names[i]}` {entry}' if blood else entry)
            name = row['scenario'].replace('|', r'\|')
            table.append(f'| {name} | ' + ' | '.join(cols) + ' |')
        for theme in THEMES:
            for mobile in (False, True):
                name = f"{key}-{'mobile-' if mobile else ''}{theme}.svg"
                svg = render(headers, chart, theme, mobile, key, title)
                (assets / name).write_text(svg)
        heading = title if blood else f'{primary} · {title}'
        sections += [f'<a id="{key}"></a>', f'### {heading}', '']
        if key.startswith('rawgrep-'):
            sections += ['Linux amd64 in Docker on ext4. Apple Silicon hosts use emulation.', '']
        sections += ['<picture>',
                     f'  <source media="(max-width: 680px) and (prefers-color-scheme: dark)" srcset="assets/{key}-mobile-dark.svg">',
                     f'  <source media="(max-width: 680px)" srcset="assets/{key}-mobile-light.svg">',
                     f'  <source media="(prefers-color-scheme: dark)" srcset="assets/{key}-dark.svg">',
                     f'  <img src="assets/{key}-light.svg" width="100%" alt="{title} in milliseconds. Full timings follow.">',
                     '</picture>', '', '<details>', '<summary>View timings as text</summary>', '', *table, '', '</details>', '']
    (folder / 'README.md').write_text('\n'.join(lines + [' · '.join(nav.values()), ''] + sections))
    print(f"Generated {folder / 'README.md'} ({len(data['rows'])} tasks, {len(groups)*4} charts, {len(errors)} exclusions)")


def update_readme(folder, root=ROOT):
    """Explicit maintainer action. Never publish a partial or quick measurement."""
    data = read_run(folder)
    expected = set(TITLES_RUN) - {'xgrep-repository'}
    groups = {row['group'] for row in data['rows']}
    if (not data['complete'] or data['runs'] < 7 or groups != expected
            or any('error' in c for row in data['rows'] for c in row['cells'].values())):
        raise SystemExit('Updating README requires a complete full run without exclusions.')
    page = root / 'README.md'
    before, marker, _ = page.read_text().partition('## Benchmarks')
    if not marker:
        raise SystemExit('No benchmark section in README.md')
    report = (folder / 'README.md').read_text()
    target = root / 'bench/results/generated'
    target.mkdir(parents=True, exist_ok=True)
    (target / 'run.json').write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')
    (target / 'assets').mkdir(exist_ok=True)
    for key in groups:
        for variant in ('dark', 'light', 'mobile-dark', 'mobile-light'):
            shutil.copyfile(folder / 'assets' / f'{key}-{variant}.svg',
                            target / 'assets' / f'{key}-{variant}.svg')
    (target / 'README.md').write_text(report)
    # Keep the full tables and methodology one link away from the charts.
    nav = next(line for line in report.splitlines() if line.startswith('[') and '](#' in line)
    charts = report[report.index('<a id='):]
    charts = re.sub(r'<details>.*?</details>\n*', '', charts, flags=re.S)
    charts = charts.replace('"assets/', '"bench/results/generated/assets/').replace(' Full timings follow.', '')
    page.write_text(before + '## Benchmarks\n\n' + nav + '\n\n'
                    '[Full timings](bench/results/generated/README.md) · [Run the benchmarks](bench/README.md)\n\n'
                    + charts.rstrip() + '\n')
