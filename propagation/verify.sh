#!/usr/bin/env bash
# Full replay with the pinned robot assets. The quick checks require no assets.
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
assets=$(realpath "${1:?Pass the MicroDuck assets directory}")
cd "$(dirname "$0")"
sha256sum --quiet -c SHA256SUMS
python -m unittest -v test_walk
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
python walk.py "$assets" "$work/propagation" --workers "${2:-6}"
diff -r results "$work/propagation"
python plot.py "$work/map.svg"
cmp map.svg "$work/map.svg"
python spot_check.py "$assets"
python recheck.py "$assets" "$work/screen"
