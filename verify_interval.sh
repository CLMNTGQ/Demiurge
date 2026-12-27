#!/usr/bin/env bash
# Rebuild the 5 ms diagnostics and compare their trajectories and summaries.
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
assets=$(realpath "${1:?Pass the MicroDuck assets directory}")
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
python interval.py --assets "$assets" --out "$work"
cmp results/interval_detail.sha256 "$work/interval_detail.sha256"
(cd "$work"; sha256sum --quiet -c interval_detail.sha256)
python interval_refinement.py --assets "$assets" --out "$work"
for file in results/interval_*.csv; do
    cmp "$file" "$work/${file##*/}"
done
python window_check.py --assets "$assets" --out "$work"
cmp results/window.csv "$work/window.csv"
python -m unittest -v test_interval test_window
echo "All interval tables and full trace digests reproduced."
