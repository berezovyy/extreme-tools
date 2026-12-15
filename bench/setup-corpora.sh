#!/bin/sh
# Builds every benchmark corpus into bench/corpora. Safe to re-run. Needs about 16 GB of disk.
set -eu
HERE="$(cd "$(dirname "$0")" && pwd)"
C="$HERE/corpora"
mkdir -p "$C"

clone_at() { # url commit dir
  [ -d "$3/.git" ] && return 0
  git init -q "$3"
  git -C "$3" fetch -q --depth 1 "$1" "$2"
  git -C "$3" checkout -q FETCH_HEAD
}

echo "1/4 source trees (Linux kernel, rust-analyzer) at pinned commits"
clone_at https://github.com/torvalds/linux.git b3b75d4f18c4fe2f2be3cb718095483d46330808 "$C/linux"
clone_at https://github.com/rust-lang/rust-analyzer.git 271bcc0ad9d89541511fbd9288e8a613b53bafc5 "$C/repo"

echo "2/4 non-git tree (97k files) and monorepo (486k files, 8.9 GB)"
python3 -I "$HERE/make_trees.py"

echo "3/4 OpenSubtitles text (about 3 GB download)"
mkdir -p "$C/subtitles"
OPUS=https://object.pouta.csc.fi/OPUS-OpenSubtitles
if [ ! -f "$C/subtitles/en.sample.txt" ]; then
  # head closes the pipe early, so curl and gunzip stop with a broken pipe: expected.
  { curl -fsSL "$OPUS/v2016/mono/en.txt.gz" | gunzip 2>/dev/null | head -n 55000000 > "$C/subtitles/en.part"; } 2>/dev/null || true
  [ "$(wc -l < "$C/subtitles/en.part")" -eq 55000000 ] || { echo "subtitles download failed" >&2; exit 1; }
  mv "$C/subtitles/en.part" "$C/subtitles/en.sample.txt"
fi
if [ ! -f "$C/subtitles/uk.txt" ]; then
  curl -fsSL -o "$C/subtitles/uk.txt.gz" "$OPUS/v2024/mono/uk.txt.gz"
  gunzip "$C/subtitles/uk.txt.gz"
fi

echo "4/4 JSON, AWK, sort, CSV and YAML files"
python3 -I "$HERE/make_data.py"
du -sh "$C"
