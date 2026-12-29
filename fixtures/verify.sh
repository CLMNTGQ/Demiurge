#!/usr/bin/env bash
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
cd "$(dirname "$0")"
python -m unittest -v test_oscillator
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
python oscillator.py "$work"
diff -r results "$work"
python coupling.py "$work/grid"
diff -r coupling "$work/grid"
