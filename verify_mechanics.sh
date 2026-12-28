#!/usr/bin/env bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
assets=$(realpath "${1:?Pass the MicroDuck assets directory}")
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
sha256sum --quiet -c SHA256SUMS.txt
python body_export.py "$assets" "$work/body"
python reference_screen.py "$work/reference_screen.csv"
python isolation.py "$assets" "$work/isolation"
python grid_check.py "$assets" "$work/grid"
python launch_grid.py "$assets" "$work/launch_grid"
for path in body isolation grid launch_grid reference_screen.csv; do
    diff -r "results/$path" "$work/$path"
done
python -m unittest -v test_isolation
