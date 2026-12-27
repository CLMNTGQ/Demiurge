#!/usr/bin/env bash
# Engineering replays only. Use the verified robot assets and the reference scenario.
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
assets=$(realpath "${1:?Pass the MicroDuck asset directory}")
if [[ $# == 3 ]]; then
    coarse=$(realpath "$2")
    fine=$(realpath "$3")
elif [[ $# != 1 ]]; then
    echo "Expected ASSETS [COARSE_DIR FINE_DIR]" >&2
    exit 2
fi
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
python refresh.py --assets "$assets" --out "$work"
python history_check.py --assets "$assets" --out "$work"
if [[ $# == 1 ]]; then
    coarse="$work/coarse"
    fine="$work/fine"
    python scenario.py scenarios/crossing.yaml --dt 0.0025 --assets "$assets" --out "$coarse"
    python scenario.py scenarios/crossing.yaml --dt 0.00125 --assets "$assets" --out "$fine"
fi
python stability.py "$coarse" "$fine" --out "$work"
for file in results/refresh_* results/history_*.csv results/stability_*.csv; do
    cmp "$file" "$work/${file##*/}"
done
python -m unittest -v test_refresh
echo "Engineering tables match. This does not qualify the simulator."
