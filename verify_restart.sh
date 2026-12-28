#!/usr/bin/env bash
# The two steps before and after the fork need distinct counters.
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
assets=$(realpath "${1:?Pass the MicroDuck assets directory}")
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
sha256sum --quiet -c SHA256SUMS.txt
python -c 'import sys; sys.exit(0 if __debug__ else 1)'
python restart.py "$assets" "$work"
cmp results/restart.csv "$work/restart.csv"
cmp results/restart_paths.csv "$work/restart_paths.csv"
python -m unittest -v test_contact.Contact.test_paired_restart
