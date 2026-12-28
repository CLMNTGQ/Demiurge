#!/usr/bin/env bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
cd "$(dirname "$0")"
sha256sum --quiet -c SHA256SUMS.txt
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
python -m unittest -v test_ladder
for fixture in ladder ramp; do
    python "$fixture.py" "$work/$fixture"
    diff -r "results/$fixture" "$work/$fixture"
done
