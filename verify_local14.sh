#!/usr/bin/env bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
assets=$(realpath "${1:?Pass the MicroDuck assets directory}")
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
sha256sum --quiet -c SHA256SUMS.txt
python -m unittest -v test_local14
python local14.py "$assets" "$work/local14"
python cone_check.py "$assets" "$work/cone"
for name in local14 cone; do diff -r "results/$name" "$work/$name"; done
