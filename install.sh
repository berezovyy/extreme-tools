#!/bin/sh
# Installs eXtreme Tools. Free for personal use, commercial use prohibited. See LICENSE.md.
#   curl -fsSL https://raw.githubusercontent.com/berezovyy/extreme-tools/main/install.sh | sh
#   ... | sh -s -- xgrep xjq          install only some tools
# XTOOLS_PREFIX   target directory   (default: ~/.local/bin)
# XTOOLS_VERSION  release tag        (default: latest)
set -eu

REPO="berezovyy/extreme-tools"
ALL="xgrep xfd xdu xjq xawk xloc xsed xsort xcsv xyq"
PREFIX="${XTOOLS_PREFIX:-$HOME/.local/bin}"
VERSION="${XTOOLS_VERSION:-latest}"
die() { echo "install: $*" >&2; exit 1; }

case "$(uname -s)/$(uname -m)" in
  Darwin/arm64) TARGET="macos-arm64" ;;
  Darwin/x86_64)
    [ "$(sysctl -n sysctl.proc_translated 2>/dev/null || echo 0)" = 1 ] || die "Intel Macs are not supported"
    TARGET="macos-arm64" ;;
  Linux/x86_64) TARGET="linux-x86_64" ;;
  Linux/aarch64 | Linux/arm64) TARGET="linux-arm64" ;;
  *) die "unsupported platform: $(uname -s) $(uname -m)" ;;
esac
if [ "$(uname -s)" = Linux ] && ! getconf GNU_LIBC_VERSION >/dev/null 2>&1; then
  die "glibc 2.30 or newer is required (musl-based systems such as Alpine are not supported)"
fi

if [ "$VERSION" = latest ]; then URL="https://github.com/$REPO/releases/latest/download"
else URL="https://github.com/$REPO/releases/download/$VERSION"; fi
URL="${XTOOLS_BASE_URL:-$URL}"

TOOLS="${*:-$ALL}"
for t in $TOOLS; do
  case " $ALL " in *" $t "*) ;; *) die "unknown tool: $t (available: $ALL)" ;; esac
done

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
FILE="extreme-tools-$TARGET.tar.gz"
echo "Downloading $FILE"
curl -fsSL -o "$TMP/$FILE" "$URL/$FILE" || die "download failed: $URL/$FILE"
curl -fsSL -o "$TMP/SHA256SUMS" "$URL/SHA256SUMS" || die "download failed: $URL/SHA256SUMS"

WANT="$(awk -v f="$FILE" '$2 == f { print $1 }' "$TMP/SHA256SUMS")"
if command -v sha256sum >/dev/null 2>&1; then GOT="$(sha256sum "$TMP/$FILE" | cut -d' ' -f1)"
else GOT="$(shasum -a 256 "$TMP/$FILE" | cut -d' ' -f1)"; fi
[ -n "$WANT" ] && [ "$WANT" = "$GOT" ] || die "checksum mismatch for $FILE"

tar -xzf "$TMP/$FILE" -C "$TMP"
mkdir -p "$PREFIX"
for t in $TOOLS; do install -m 755 "$TMP/extreme-tools-$TARGET/$t" "$PREFIX/$t"; done
echo "Installed to $PREFIX: $TOOLS"
case ":$PATH:" in *":$PREFIX:"*) ;; *) echo "Add it to your PATH:  export PATH=\"$PREFIX:\$PATH\"" ;; esac
