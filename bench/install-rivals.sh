#!/bin/sh
# Installs every competitor used by the benchmarks (macOS, Homebrew) into bench/rivals/bin.
set -eu
HERE="$(cd "$(dirname "$0")" && pwd)"
B="${XTOOLS_BENCH_HOME:-$HERE/..}/bench/rivals/bin"
mkdir -p "$B"

if [ "$#" -eq 0 ]; then
brew install -q hyperfine ripgrep ugrep zstd fd bfs jq jaq gojq mawk gawk dua-cli dust gdu gnu-sed sd \
  coreutils uutils-coreutils tokei scc cloc yq dasel qsv xan miller csvtk

PREFIX="$(brew --prefix)"
for t in rg ugrep hyperfine fd jq jaq mawk gawk dua dust gsed sd gsort tokei scc yq qsv; do
  ln -sf "$PREFIX/bin/$t" "$B/$t"
done

fi
WANTED=" $* "
# The bgrep family (bgrep, bfd, bdu, bjq, bawk) ships as prebuilt binaries.
install_b() {
  tool="$1"; ver="$2"
  case "$WANTED" in "  "|*" $tool "*) ;; *) return 0 ;; esac
  if [ -x "$B/$tool" ] && "$B/$tool" --version 2>&1 | grep -q "$ver"; then
    return 0
  fi
  T=$(mktemp -d)
  url_base="https://blood-lang.org/releases/$tool/v$ver"
  tgz="$tool-$ver-macos-arm64.tar.gz"
  curl -fsSL -o "$T/$tgz" "$url_base/$tgz"
  curl -fsSL -o "$T/SUMS" "$url_base/SHA256SUMS.txt"
  want=$(awk -v f="$tgz" '$2==f{print $1}' "$T/SUMS")
  got=$(shasum -a 256 "$T/$tgz" | awk '{print $1}')
  if [ -z "$want" ] || [ "$want" != "$got" ]; then
    echo "$tool $ver sha256 mismatch: got=$got want=$want" >&2
    rm -rf "$T"
    exit 1
  fi
  mkdir -p "$T/out"
  tar -xzf "$T/$tgz" -C "$T/out"
  bin_path=$(find "$T/out" -type f -name "$tool" | head -1)
  install -m 755 "$bin_path" "$B/$tool"
  rm -rf "$T"
}

install_b bgrep "${BGREP_VERSION:-0.1.7}"
install_b bfd   "${BFD_VERSION:-0.1.2}"
install_b bdu   "${BDU_VERSION:-0.1.1}"
install_b bjq   "${BJQ_VERSION:-0.1.1}"
install_b bawk  "${BAWK_VERSION:-0.1.1}"
echo "Competitors ready in $B"
