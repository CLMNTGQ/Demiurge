#!/usr/bin/env bash
# Run from the repository root with the pinned robot and motor assets.
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
assets=$(realpath "${1:?Pass the MicroDuck assets directory}")
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
sha256sum --quiet -c SHA256SUMS.txt
python first_divergence.py "$assets" "$work"
diff -r results/first_divergence "$work"
python -m unittest -v test_first_divergence
