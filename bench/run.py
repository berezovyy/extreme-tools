"""Run the public benchmarks in a separate, checksummed workspace."""
import argparse
import datetime
import hashlib
import json
import os
import platform
import re
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path
from statistics import median

sys.path.insert(0, str(Path(__file__).resolve().parent))
os.environ['XTOOLS_BENCH_HOME'] = str(Path(os.environ['XTOOLS_BENCH_HOME']).resolve())
from inputs import DATA, HOME, PINS, digest, prepare, tree_hash
from check_fixture import check_summary
from setup import dependencies, release
import bench_suite as suite
import bench_blood as blood

TOOLS = ['xgrep', *suite.ALL_SUITES]
SYSTEM = {'find', 'du', 'awk', 'sed', 'sort', 'grep'}
EXTRA = {
    'xgrep': ('linux repo subtitles pcre.txt', 'rg bgrep ugrep zstd'),
    'xawk': ('', 'mawk bawk'),
    'xjq': ('', 'jq bjq jaq'),
    'blood': ('linux repo awk jq', 'fd bfd bdu rg bgrep bjq jq bawk gsed qsv'),
    'rawgrep': ('subtitles', 'docker'),
}


def requirements(selected):
    names, tools = set(), set()
    for key in selected:
        if key in suite.ALL_SUITES:
            spec = suite.build_suite(key)
            tools.update(t.split()[0] for t in spec['tools'])
            names.update(cwd.name for _, cwd, _, _ in spec['rows'])
            if key == 'xyq':
                names.add('jq')
        inputs, rivals = EXTRA.get(key, ('', ''))
        names.update(inputs.split())
        tools.update(rivals.split())
    return names, tools - set(TOOLS) - SYSTEM


def signature(mode, data, name):
    if mode in ('lines', 'counts', 'bytes'):
        return blood.signature(data, mode)
    if mode == 'search':
        return str(len(data.splitlines()))
    if mode == 'count':
        return str(int(data.strip()))
    if mode == 'csv_rows_count':
        import csv
        import io
        rows = csv.reader(io.StringIO(data.decode()))
        h = hashlib.sha256()
        for fields in rows:
            h.update(repr(fields).encode() + b'\n')
        return h.hexdigest()
    return suite.norm_parity(mode, data, name)


def timed(argv, cwd, env, stdin, runs, expected):
    with tempfile.NamedTemporaryFile(suffix='.json') as export:
        cmd = ['hyperfine', '-N', '--output', 'pipe', '--style', 'none', '-w', '1',
               '-r', str(runs), '--export-json', export.name]
        if stdin:
            cmd += ['--input', str(stdin)]
        if expected:
            cmd += ['--ignore-failure']
        subprocess.run(cmd + [shlex.join(argv)], cwd=cwd, env=env, check=True, timeout=600 * (runs + 1))
        result = json.load(export)['results'][0]
    if 'measurements' in result:
        samples = result['measurements']
        codes = [m['exit_code'] for m in samples]
        times = [m['time_wall_clock']['value'] for m in samples]
        rss = [m['memory_peak_resident']['value'] for m in samples]
    else:
        times, codes = result['times'], result['exit_codes']
        with open(stdin or os.devnull, 'rb') as fin:
            probe = subprocess.run(['/usr/bin/time', '-l', *argv], cwd=cwd, env=env,
                                   stdin=fin, capture_output=True, timeout=600)
        peak = re.search(rb'(\d+)\s+maximum resident set size', probe.stderr)
        if probe.returncode != expected or not peak:
            raise ValueError('peak RSS probe failed')
        rss = [int(peak.group(1))]
    if codes != [expected] * runs or len(times) != runs:
        raise ValueError('unexpected timed exit code or sample count')
    return dict(times=times, median=median(times), peak_rss_bytes=median(rss) if rss else None)


class Run:
    def __init__(self, folder, info, runs):
        self.folder, self.info, self.runs = folder, info, runs
        self.info['rows'] = []
        self.info['binaries'] = {}
        self.env = dict(suite.ENV, HOME=str(folder / 'home'), XDG_CACHE_HOME=str(folder / 'home/cache'))
        (folder / 'home').mkdir()

    def save(self):
        tmp = self.folder / 'run.tmp'
        tmp.write_text(json.dumps(self.info, indent=2, ensure_ascii=False) + '\n')
        tmp.replace(self.folder / 'run.json')

    def record(self, group, label, cwd, commands, ref, mode, locale='C', empty=False):
        print(f'{group}: {label}', flush=True)
        env = dict(self.env, LC_ALL=locale, LANG=locale)
        cells, checks = {}, {}
        row = dict(group=group, scenario=label, input=cwd.name, reference=ref, check=mode,
                   locale=locale, cells=cells)
        for tool, (argv, stdin) in commands.items():
            binary = Path(argv[0])
            name = binary.name
            if name not in self.info['binaries']:
                version = platform.platform() if name in SYSTEM else suite.tool_version(name)
                self.info['binaries'][name] = dict(version=version, sha256=digest(binary))
            cell = cells[tool] = dict(argv=suite.public_argv(argv),
                                      stdin=str(stdin.relative_to(DATA)) if stdin else None)
            try:
                with open(stdin or os.devnull, 'rb') as fin:
                    proc = subprocess.run(argv, cwd=cwd, stdin=fin, capture_output=True, env=env, timeout=600)
                cell['exit'] = proc.returncode
                if proc.returncode != 0 and not (empty and proc.returncode == 1 and not proc.stdout):
                    raise ValueError(f'exit {proc.returncode}: {proc.stderr[:150]!r}')
                if not proc.stdout and not empty and not (group == 'xsort' and '-c' in argv):
                    raise ValueError('empty output')
                value = signature(mode, proc.stdout, tool)
                if value == 'NONEMPTY':
                    cell['fixture'] = check_summary(argv, env, group)
                checks[tool] = cell['signature'] = value
            except (ValueError, subprocess.SubprocessError, IndexError, KeyError) as exc:
                cell['error'] = str(exc)
        for tool, (argv, stdin) in commands.items():
            cell = cells[tool]
            if tool not in checks:
                continue
            if ref not in checks or (checks[tool] != checks[ref] and checks[tool] != 'NONEMPTY'):
                cell['error'] = 'missing reference or output mismatch'
                continue
            try:
                cell.update(timed(argv, cwd, env, stdin, self.runs, cell['exit']))
            except (ValueError, subprocess.SubprocessError) as exc:
                cell['error'] = str(exc)
        for tool, cell in cells.items():
            if 'error' in cell:
                print(f"  excluded {tool}: {cell['error']}", flush=True)
        self.info['rows'].append(row)
        self.save()

    def standard(self, key):
        spec = suite.build_suite(key)
        for label, cwd, args, mode in spec['rows']:
            built = {t: spec['cmd'](t, args) for t in spec['tools']}
            commands = {t: cmd for t, cmd in built.items() if cmd}
            ref = spec['ref_tool'] if spec['ref_tool'] in commands else 'bdu'
            self.record(key, label, cwd, commands, ref, mode)

    def comparison(self, group, label, cwd, commands, ref, mode='lines', locale='C'):
        args = {t: (blood.command(t, flags), None) for t, flags in commands.items()}
        self.record(group, label, cwd, args, ref, mode, locale, 'no matches' in label)

    def search(self):
        import bench_xgrep as search
        for row in search.ROWS:
            label, cwd, flags, _ = row
            commands = {t: (search.argv_for(t, row), None) for t in search.TOOLS}
            if cwd in (search.LINUX, search.SUBS):
                extra = ['-rI', '--ignore-files'] if cwd == search.LINUX else []
                commands['ugrep'] = (blood.command('ugrep', extra + flags), None)
            self.record('xgrep', label, cwd, commands, 'rg', 'count' if cwd == search.SUBS else 'search',
                        'en_US.UTF-8', 'no match' in label)
        self.comparison('pcre', 'Repeated word · 1 GiB', DATA,
                        dict.fromkeys(['xgrep', 'bgrep', 'rg'], ['-P', '-c', r'(\w+)\s+\1\b', 'pcre.txt']),
                        'rg', 'count', 'en_US.UTF-8')
        for name in ('repo', 'linux'):
            self.comparison('listing', name + ' · --files', DATA / name,
                            dict.fromkeys(['xgrep', 'bgrep', 'rg'], ['--files']), 'rg')

    def extras(self, selected):
        if 'xfd' in selected:
            for flags in (['-t', 'f', '-t', 'e'], ['-t', 'e'], ['-S', '+1m'], []):
                self.comparison('discovery', 'linux · ' + (' '.join(flags) or 'default'), DATA / 'linux',
                                dict.fromkeys(['xfd --no-cache', 'bfd', 'fd'], [*flags, '', '.']), 'fd', 'fd_paths')
        if 'xawk' in selected:
            for expr in ['index($0, "ERROR")', 'index($0, "ERROR") > 0', '/ERROR/ { print $0 }',
                         'index($0, "ERROR") == 0', 'index($0, "ERROR") { c++ } END { print c }']:
                self.comparison('filters', expr, DATA / 'awk',
                                dict.fromkeys(['xawk', 'bawk', 'mawk'], [expr, 'log_55mb.txt']), 'mawk', 'bytes')
        if 'blood' in selected:
            def pair(label, cwd, commands, ref, env, mode='lines'):
                self.comparison('blood', label + ' · ' + cwd.name, cwd, commands, ref, mode)
            blood.pairs(self.folder / 'home', pair)
        if selected & {'xgrep', 'xfd', 'xjq', 'xawk'}:
            def supplement(label, cwd, commands, ref, env, mode='lines'):
                tool = next(iter(commands)).split()[0]
                if tool not in selected:
                    return
                group = cwd.name if tool == 'xgrep' else tool + '-extra'
                if cwd.name == 'zstd':
                    self.info['inputs']['zstd'] = tree_hash(cwd)
                self.comparison(group, label, cwd, commands, ref, mode, env['LC_ALL'])
            with tempfile.TemporaryDirectory(dir=self.folder) as tmp:
                blood.collect(Path(tmp), supplement, selected=selected)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    choice = ap.add_mutually_exclusive_group()
    choice.add_argument('--tool', choices=TOOLS)
    choice.add_argument('--suite', choices=('all', 'macos', 'blood', 'rawgrep'), default='all')
    choice.add_argument('--charts-only', action='store_true', help='regenerate from saved run.json')
    ap.add_argument('--quick', action='store_true', help='two timed repetitions per command instead of seven')
    ap.add_argument('--update-readme', action='store_true',
                    help='replace the project benchmark section from a full validated run')
    ap.add_argument('--output', type=Path, help='new results directory, or existing directory for --charts-only')
    args = ap.parse_args()
    if args.update_readme and (args.quick or args.tool or args.suite != 'all'):
        ap.error('--update-readme requires all suites and normal repetitions')
    from report import generate, update_readme
    latest = HOME / 'latest'
    if args.charts_only:
        if not args.output and not latest.is_file():
            ap.error('No saved run. Run ./bench/run.sh --tool xawk --quick first.')
        folder = args.output or Path(latest.read_text().strip())
        if not (folder / 'run.json').is_file():
            ap.error(f'No run.json under {folder}')
        generate(folder)
        if args.update_readme:
            update_readme(folder)
        return
    selected = {args.tool} if args.tool else {
        'blood': {'blood'}, 'rawgrep': {'rawgrep'}, 'macos': set(TOOLS + ['blood']),
        'all': set(TOOLS + ['blood', 'rawgrep'])}[args.suite]
    if sys.platform == 'linux' and args.suite == 'all' and not args.tool:
        print('Linux host: running the Linux suite only. macOS comparisons require Apple Silicon.')
        selected = {'rawgrep'}
    native = selected - {'rawgrep'}
    if native and (sys.platform, platform.machine()) != ('darwin', 'arm64'):
        ap.error('The native comparisons require Apple Silicon macOS. Use --suite rawgrep for Linux.')
    date = datetime.datetime.now().astimezone()
    folder = (args.output or HOME / 'runs' / date.strftime('%Y%m%d-%H%M%S')).resolve()
    if folder.exists() and any(folder.iterdir()):
        ap.error('Results already exist. Choose a new --output directory.')
    print(f'Results: {folder}', flush=True)
    names, tools = requirements(selected)
    if native:
        if 'XTOOLS_BIN' not in os.environ:
            os.environ['XTOOLS_BIN'] = str(release('macos-arm64'))
        else:
            os.environ['XTOOLS_BIN'] = str(Path(os.environ['XTOOLS_BIN']).resolve())
        blood.BIN = Path(os.environ["XTOOLS_BIN"])
        required = native - {'blood'}
        if 'blood' in native:
            required |= {'xgrep', 'xfd', 'xdu', 'xjq', 'xawk', 'xsed', 'xcsv'}
        for tool in sorted(required):
            if not os.access(blood.BIN / tool, os.X_OK):
                ap.error(f'Missing executable: {blood.BIN / tool}')
        dependencies((tools - {'docker'}) | {'hyperfine'})
    verified = prepare(names)
    cpu = platform.processor()
    if sys.platform == 'darwin':
        cpu = subprocess.run(['sysctl', '-n', 'machdep.cpu.brand_string'], capture_output=True,
                             text=True).stdout.strip() or cpu
    info = dict(date=date.isoformat(), machine=cpu, os=platform.platform(), cores=os.cpu_count(),
                selected=sorted(selected), inputs=verified, commits={k:v[1] for k,v in PINS.items() if k in names},
                runs=2 if args.quick else 7, warmups=1, complete=False)
    if native:
        info['hyperfine'] = subprocess.check_output(['hyperfine', '--version'], text=True).strip()
        if 'zstd' in tools:
            info['zstd'] = subprocess.check_output(['zstd', '--version'], text=True).strip()
    folder.mkdir(parents=True, exist_ok=True)
    run = Run(folder, info, info['runs'])
    run.save()
    latest.write_text(str(folder))
    if 'blood' in selected:
        run.extras({'blood'})
    for key in suite.ALL_SUITES:
        if key in selected:
            run.standard(key)
    run.extras(selected - {'blood'})
    if 'xgrep' in selected:
        run.search()
    if 'rawgrep' in selected:
        from linux import compare
        try:
            compare(run)
        except (OSError, subprocess.CalledProcessError, SystemExit):
            if info['rows']:
                generate(folder)
            raise
    info['complete'] = True
    run.save()
    generate(folder)
    if args.update_readme:
        update_readme(folder)
    if any('error' in c for row in info['rows'] for c in row['cells'].values()):
        raise SystemExit('Some measurements failed validation. See exclusions in the report.')


if __name__ == '__main__':
    try:
        main()
    except (OSError, subprocess.CalledProcessError) as error:
        raise SystemExit(f'Benchmark failed: {error}') from error
