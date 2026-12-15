#!/bin/sh
set -eu
HERE=$(CDPATH= cd "$(dirname "$0")" && pwd)
export XTOOLS_BENCH_HOME="${XTOOLS_BENCH_HOME:-$HERE/../.bench}"
exec python3 -I "$HERE/run.py" "$@"
