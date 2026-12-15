"""Prepare only the inputs needed by a selected run and verify their contents."""
import hashlib
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
HOME = Path(os.environ['XTOOLS_BENCH_HOME'])
DATA = HOME / 'bench/corpora'
CHECKSUMS = dict(line.split()[::-1] for line in (HERE / 'data.sha256').read_text().splitlines())
PINS = {'repo': ('rust-lang/rust-analyzer', '271bcc0ad9d89541511fbd9288e8a613b53bafc5'),
        'linux': ('torvalds/linux', 'b3b75d4f18c4fe2f2be3cb718095483d46330808')}


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def tree_hash(root):
    h = hashlib.sha256()
    for base, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d != '.git')
        for name in sorted(files + [d for d in dirs if (Path(base) / d).is_symlink()]):
            p = Path(base) / name
            value = 'link:' + os.readlink(p) if p.is_symlink() else digest(p)
            h.update(os.fsencode(p.relative_to(root)) + b'\0' + os.fsencode(value) + b'\0')
    return h.hexdigest()


def checkout(name):
    url, commit = PINS[name]
    path = DATA / name
    if not path.exists():
        with tempfile.TemporaryDirectory(dir=DATA) as scratch:
            tree = Path(scratch) / name
            subprocess.run(['git', 'init', '-q', tree], check=True)
            git = ['git', '-C', str(tree), '-c', 'core.autocrlf=false', '-c', 'checkout.workers=1']
            subprocess.run(git + ['fetch', '--depth=1', f'https://github.com/{url}.git', commit], check=True)
            subprocess.run(git + ['checkout', '-q', '--detach', commit], check=True)
            # Match the case-insensitive APFS checkout on case-sensitive hosts.
            # For colliding tracked names, Git's last path is the one on disk.
            if name == 'linux':
                seen = set()
                paths = subprocess.check_output(git + ['ls-files', '-z']).split(b'\0')
                for raw in reversed(paths[:-1]):
                    if raw.lower() in seen:
                        file = tree / os.fsdecode(raw)
                        if file.name in os.listdir(file.parent):
                            file.unlink()
                    seen.add(raw.lower())
            tree.rename(path)
    git = ['git', '-C', str(path)]
    if subprocess.check_output(git + ['rev-parse', 'HEAD'], text=True).strip() != commit:
        raise SystemExit(f'Expected {path} at {commit}. Use a fresh XTOOLS_BENCH_HOME.')


def pcre_input():
    target = DATA / 'pcre.txt'
    if target.exists():
        return
    remaining = 1 << 30
    tmp = target.with_suffix('.part')
    with tmp.open('wb') as out:
        for p in sorted((DATA / 'linux').rglob('*.[ch]'), key=os.fsencode):
            if not p.is_file() or p.is_symlink() or p.suffix not in ('.c', '.h'):
                continue
            data = p.read_bytes()[:remaining]
            out.write(data)
            remaining -= len(data)
            if remaining == 0:
                break
    tmp.replace(target)


def prepare(names):
    DATA.mkdir(parents=True, exist_ok=True)
    if 'pcre.txt' in names:
        names.add('linux')
    for name in sorted(names & PINS.keys()):
        checkout(name)
    if 'subtitles' in names:
        subprocess.run(['sh', HERE / 'setup-corpora.sh', '--subtitles'], check=True)
    if 'pcre.txt' in names:
        pcre_input()
    if names & {'awk', 'csv', 'sort', 'jq', 'yq'}:
        subprocess.run([sys.executable, '-I', HERE / 'make_data.py'], check=True)
    verified = {}
    for name, expected in CHECKSUMS.items():
        if name.split('/')[0] not in names:
            continue
        path = DATA / name
        print(f'Checking {name}', flush=True)
        actual = tree_hash(path) if path.is_dir() else digest(path)
        if actual != expected:
            raise SystemExit(f'Checksum mismatch: {path} ({actual}). Use a fresh XTOOLS_BENCH_HOME.')
        verified[name] = actual
    if names - {n.split('/')[0] for n in verified}:
        raise SystemExit('Missing input checksum')
    return verified
