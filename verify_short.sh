#!/usr/bin/env bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
assets=$(realpath "${1:?Pass the MicroDuck assets directory}")
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
sha256sum --quiet -c SHA256SUMS.txt
python short_replay.py "$assets" "$work" --workers "${2:-3}"
python short_summary.py "$work"
diff -r results/short "$work"
python -m unittest -v test_short_replay
