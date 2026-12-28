#!/usr/bin/env bash
# Replay with MuJoCo, pinned MicroDuck and BAM assets. Run from repository root.
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
assets=$(realpath "${1:?Pass the MicroDuck assets directory}")
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
sha256sum --quiet -c SHA256SUMS.txt
for cmd in 6 2; do
    python feedback12.py "$assets" "$work" "$cmd" --workers "${2:-3}"
done
python feedback12_summary.py "$work"
diff -r results/feedback12 "$work"
python -m unittest -v test_feedback12
