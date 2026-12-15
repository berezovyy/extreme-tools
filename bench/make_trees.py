#!/usr/bin/env python3
"""Build two large trees from bench/corpora/linux:
  1. linux-nogit    (97k files, 1.6 GB): the Linux tree without .git
  2. chromium-500k  (486k files, 8.9 GB): five copies of it, with Chromium-style
     TODO(crbug.com/NNNNNN) comments added to about 1.2% of the source files

Every file is written with its own bytes (no APFS clones or hardlinks), so page-cache
behavior matches a real tree.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import shutil
import sys
import time
import tempfile

ROOT = Path(os.environ.get("XTOOLS_BENCH_HOME", Path(__file__).resolve().parent.parent))
LINUX_SRC = ROOT / "bench" / "corpora" / "linux"
LINUX_NOGIT = ROOT / "bench" / "corpora" / "linux-nogit"
CHROMIUM_500K = ROOT / "bench" / "corpora" / "chromium-500k"

CRBUG_SNIPPETS = [
    b"\n// TODO(crbug.com/1234567): migrate legacy Mojo channel.\n",
    b"\n/* TODO(crbug.com/987654): remove fallback after M135. */\n",
    b"\n// todo(crbug.com/40219831): verify compositor frame timing.\n",
    b"\n// TODO(alex.smith): tighten sandbox policy on macOS.\n",
    b"\n/* TODO(chromium-dev): avoid extra copy in IPC buffer. */\n",
]


def collect_source_tree(src: Path) -> tuple[list[str], list[str]]:
    dirs: list[str] = []
    files: list[str] = []
    src_str = str(src)
    prefix_len = len(src_str) + 1
    for dirpath, dirnames, filenames in os.walk(src_str):
        dirnames[:] = [d for d in dirnames if d != ".git"]
        rel_dir = dirpath[prefix_len:] if len(dirpath) > len(src_str) else ""
        if rel_dir:
            dirs.append(rel_dir)
        for fn in filenames:
            full = os.path.join(dirpath, fn)
            if not os.path.islink(full):
                rel = os.path.join(rel_dir, fn) if rel_dir else fn
                files.append(rel)
    return sorted(dirs), sorted(files)


def copy_real_file(src_path: str, dst_path: str, append_bytes: bytes = b"") -> int:
    with open(src_path, "rb") as fin:
        data = fin.read()
    with open(dst_path, "wb") as fout:
        fout.write(data)
        if append_bytes:
            fout.write(append_bytes)
    return len(data) + len(append_bytes)


def build_tree(
    dst_root: Path,
    dirs: list[str],
    files: list[str],
    shards: list[str],
    inject_crbug: bool,
    workers: int = 12,
) -> tuple[int, int]:
    if dst_root.exists():
        print(f"[setup] {dst_root} already exists; skipping (pass --force to rebuild)")
        return 0, 0
    t0 = time.perf_counter()
    final = dst_root
    staging = tempfile.TemporaryDirectory(dir=final.parent)
    dst_root = Path(staging.name) / final.name
    dst_root.mkdir()
    for sh in shards:
        base = dst_root / sh if sh else dst_root
        base.mkdir(parents=True, exist_ok=True)
        for d in dirs:
            os.makedirs(base / d, exist_ok=True)

    src_str = str(LINUX_SRC)
    total_files = 0
    total_bytes = 0

    def copy_chunk(chunk_items: list[tuple[str, str, bytes]]) -> tuple[int, int]:
        n = 0
        b = 0
        for s, d, extra in chunk_items:
            b += copy_real_file(s, d, extra)
            n += 1
        return n, b

    tasks: list[tuple[str, str, bytes]] = []
    for sh_idx, sh in enumerate(shards):
        base = str(dst_root / sh if sh else dst_root)
        for f_idx, rel in enumerate(files):
            extra = b""
            # Inject Chromium-style TODO(crbug.com/...) into ~1.2% of text C/H/py/txt files (~5,000+ matches across 500k files)
            if inject_crbug and ((f_idx + sh_idx * 17) % 83 == 0):
                if rel.endswith((".c", ".h", ".rs", ".py", ".txt", ".S")):
                    extra = CRBUG_SNIPPETS[(f_idx + sh_idx) % len(CRBUG_SNIPPETS)]
            tasks.append((os.path.join(src_str, rel), os.path.join(base, rel), extra))

    chunk_size = 512
    chunks = [tasks[i : i + chunk_size] for i in range(0, len(tasks), chunk_size)]
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for n, b in ex.map(copy_chunk, chunks):
            total_files += n
            total_bytes += b

    dst_root.rename(final)
    staging.cleanup()
    dt = time.perf_counter() - t0
    print(
        f"[setup] Built {dst_root.name}: {total_files:,} files, "
        f"{total_bytes / (1024**3):.2f} GiB in {dt:.1f}s"
    )
    return total_files, total_bytes


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true", help="Rebuild existing corpora")
    ap.add_argument("--only", choices=["all", "linux-nogit", "chromium-500k"], default="all")
    args = ap.parse_args()

    if not LINUX_SRC.is_dir():
        print(f"ERROR: missing source corpus {LINUX_SRC}", file=sys.stderr)
        sys.exit(1)

    if args.force:
        if args.only in ("all", "linux-nogit") and LINUX_NOGIT.exists():
            shutil.rmtree(LINUX_NOGIT)
        if args.only in ("all", "chromium-500k") and CHROMIUM_500K.exists():
            shutil.rmtree(CHROMIUM_500K)

    print(f"[setup] Scanning {LINUX_SRC} (excluding .git)...")
    dirs, files = collect_source_tree(LINUX_SRC)
    print(f"[setup] Source template: {len(dirs):,} dirs, {len(files):,} regular files")

    if args.only in ("all", "linux-nogit"):
        build_tree(LINUX_NOGIT, dirs, files, shards=[""], inject_crbug=False)
    if args.only in ("all", "chromium-500k"):
        shards = [f"shard_{i}" for i in range(5)]
        build_tree(CHROMIUM_500K, dirs, files, shards=shards, inject_crbug=True)


if __name__ == "__main__":
    main()
