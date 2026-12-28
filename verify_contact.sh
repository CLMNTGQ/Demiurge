#!/usr/bin/env bash
# Engineering evaluator only. No raw sensor release.
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
assets=$(realpath "${1:?Pass the MicroDuck assets directory}")
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
sha256sum --quiet -c SHA256SUMS.txt
python -c 'assertions = __debug__; exit(0 if assertions else 1)'
python impulses.py --assets "$assets" --out "$work"
for win in native contact adjacent; do
    for arm in original refresh; do
        python phases.py "$assets" "$work" "$arm" "$win"
    done
done
python excitation.py "$assets" "$work"
diff -r results/phases "$work"
python -m unittest -v test_contact
