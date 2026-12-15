"""Resolve verified release archives and the rivals used by this run."""
import os
import shutil
import subprocess
from pathlib import Path

from inputs import HERE, HOME, digest

RIVALS = HOME / 'bench/rivals/bin'
FORMULAS = {'rg': 'ripgrep', 'dua': 'dua-cli', 'gsed': 'gnu-sed', 'gdu-go': 'gdu',
            'uu-sort': 'uutils-coreutils', 'gsort': 'coreutils', 'mlr': 'miller'}
BLOOD = {'bfd', 'bdu', 'bgrep', 'bjq', 'bawk'}


def release(target):
    override = 'XTOOLS_LINUX_BIN' if target.startswith('linux') else 'XTOOLS_BIN'
    folder = 'extreme-tools-' + target
    filename = folder + '.tar.gz'
    sums = dict(line.split()[::-1] for line in (HERE / 'releases.sha256').read_text().splitlines())
    cache = HOME / 'downloads'
    cache.mkdir(parents=True, exist_ok=True)
    archive = HERE.parent / 'dist' / filename
    if not archive.is_file():
        archive = cache / filename
    if not archive.is_file():
        url = os.environ.get('XTOOLS_BASE_URL', 'https://github.com/berezovyy/extreme-tools/releases/latest/download')
        tmp = archive.with_suffix('.part')
        try:
            subprocess.run(['curl', '-fSL', '--retry', '2', '-o', tmp, f'{url}/{filename}'], check=True)
        except subprocess.CalledProcessError as exc:
            raise SystemExit(f'Download failed. Put {filename} in dist/ or set {override}.') from exc
        if digest(tmp) != sums[filename]:
            raise SystemExit(f'Release changed. Supply the matching {filename} in dist/ or set {override}.')
        tmp.replace(archive)
    if digest(archive) != sums[filename]:
        raise SystemExit(f'Invalid checksum for {archive}')
    subprocess.run(['tar', '-xzf', archive, '-C', cache], check=True)
    return cache / folder


def dependencies(tools):
    RIVALS.mkdir(parents=True, exist_ok=True)
    blood = tools & BLOOD
    if blood:
        subprocess.run(['sh', HERE / 'install-rivals.sh', *sorted(blood)], check=True)
    needed = tools - blood
    missing = [t for t in sorted(needed) if not shutil.which(t)]
    if missing:
        if not shutil.which('brew'):
            raise SystemExit('Install Homebrew or supply on PATH: ' + ', '.join(missing))
        subprocess.run(['brew', 'install', *[FORMULAS.get(t, t) for t in missing]], check=True)
    for t in needed:
        path = shutil.which(t)
        if not path:
            raise SystemExit(f'Missing executable: {t}')
        link = RIVALS / t
        if link.is_symlink() and link.resolve() != Path(path).resolve():
            link.unlink()
        if not link.exists():
            link.symlink_to(Path(path).absolute())
