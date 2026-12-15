"""Collect the two isolated ext4 layouts with the existing Docker harness."""
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from inputs import DATA, HERE, digest
from setup import release


def compare(run):
    if not shutil.which('docker'):
        raise SystemExit('Start Docker and rerun --suite rawgrep. See bench/README.md.')
    xbin = os.environ.get('XTOOLS_LINUX_BIN') or release('linux-x86_64')
    run.info['linux'] = {}
    for disk in ['disk', 'image']:
        print(f'Running Docker ext4 {disk}', flush=True)
        with tempfile.TemporaryDirectory(dir=run.folder) as tmp:
            root = Path(tmp)
            (root / 'bench/results/raw').mkdir(parents=True)
            shutil.copy(HERE / 'bench_rawgrep.py', root / 'bench')
            env = dict(os.environ, DISK=disk, BENCH_ROOT=tmp, BENCH_CORPORA=str(DATA),
                       BENCH_RUNS=str(run.runs), HOST_LABEL=run.info['machine'])
            subprocess.run(['sh', HERE / 'run_rawgrep_linux.sh', xbin], env=env, check=True)
            result = json.loads(next((root / 'bench/results/raw').glob('*.json')).read_text())
        rows = result.pop('rows')
        result['xgrep_sha256'] = digest(Path(xbin) / 'xgrep')
        run.info['linux'][disk] = result
        for row in rows:
            for cell in row['cells'].values():
                if not cell['matches_rg']:
                    cell['error'] = 'count differs from rg'
                    cell.pop('median', None)
            row.update(group='rawgrep-' + disk, reference='rg', check='count', locale='C.UTF-8')
            run.info['rows'].append(row)
        run.save()
