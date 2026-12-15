#!/bin/sh
# xgrep vs rawgrep on a real ext4 filesystem, inside a privileged Docker container.
# Needs Docker, the corpora from setup-corpora.sh and about 16 GB of free disk for the ext4 image.
#   sh bench/run_rawgrep_linux.sh [dir with the linux-x86_64 xgrep binary]
# DISK=disk (default) puts the filesystem at an offset, so it behaves like a partition on a real disk.
# DISK=image mounts the image file directly, where xgrep can read the image itself.
# rawgrep 0.3.1 is published for x86_64 only, so on Apple Silicon both tools run under emulation.
set -eu
ROOT="${BENCH_ROOT:-$(cd "$(dirname "$0")/.." && pwd)}"
XBIN="$(cd "${1:-$ROOT/dist/extreme-tools-linux-x86_64}" && pwd)"
CORPORA="$(cd "${BENCH_CORPORA:-$ROOT/bench/corpora}" && pwd -P)"
DISK="${DISK:-disk}"
case "$DISK" in disk) OFFSET=1048576 ;; image) OFFSET=0 ;; *) echo "DISK must be disk or image" >&2; exit 1 ;; esac
docker run --rm --platform linux/amd64 --privileged \
  -v "$ROOT:/work" -v "$CORPORA:/corpora:ro" -v "$XBIN:/xtools:ro" \
  -e BENCH_RUNS="${BENCH_RUNS:-}" -e XTOOLS_BIN=/xtools -e DISK="$DISK" -e OFFSET="$OFFSET" -e HOST_LABEL="${HOST_LABEL:-$(uname -m) host}" debian:trixie bash -euc '
    export DEBIAN_FRONTEND=noninteractive
    apt-get update -qq && apt-get install -y -qq ripgrep hyperfine e2fsprogs time python3 curl ca-certificates >/dev/null
    curl -fsSL -o /usr/local/bin/rawgrep https://github.com/rakivo/rawgrep/releases/download/v0.3.1/rawgrep-x86_64
    echo "be60d1f23e68e057935d390cda545af67ad74a7659892811f63c3ca7aa1a9606  /usr/local/bin/rawgrep" | sha256sum -c -
    chmod +x /usr/local/bin/rawgrep
    truncate -s 16G /var/tmp/bench.ext4
    DEV="$(losetup -f --show -o "$OFFSET" /var/tmp/bench.ext4)"
    trap "umount -l /mnt/ext4; losetup -d $DEV" EXIT
    mke2fs -q -t ext4 -N 1000000 "$DEV"
    mkdir -p /mnt/ext4
    mount "$DEV" /mnt/ext4
    echo "Copying corpora to ext4"
    cp -a /corpora/subtitles /mnt/ext4/
    # Remount so the journal of the fresh copy is written out, as on a disk whose files are at rest.
    umount /mnt/ext4
    mount "$DEV" /mnt/ext4
    python3 -I /work/bench/bench_rawgrep.py --host-label "$HOST_LABEL" --disk "$DISK"'
