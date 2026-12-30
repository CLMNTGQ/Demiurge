#!/usr/bin/env bash
# Replay every quartet and compare the regenerated tables with the archive.
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
assets=$(realpath "${1:?Pass the MicroDuck assets directory}")
cd "$(dirname "$0")"
sha256sum --quiet -c SHA256SUMS
python -m unittest -v test_prefix
folder=$(mktemp -d)
trap 'rm -rf "$folder"' EXIT
python replay.py "$assets" "$folder" --workers "${2:-3}"
python summarize.py "$folder"
diff -r results "$folder"
