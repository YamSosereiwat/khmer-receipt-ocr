#!/usr/bin/env bash
set -euo pipefail

project_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$project_root"

dataset_root="data/external/wildkhmer_st"
for folder in "$dataset_root" "$dataset_root/images" "$dataset_root/annotations"; do
    mkdir -p "$folder"
    touch "$folder/.gitkeep"
done

if [[ ! -x .venv/bin/python ]]; then
    echo "Creating .venv..."
    python3 -m venv .venv
fi

# shellcheck disable=SC1091
source .venv/bin/activate
python -m pip install jiwer

echo "WildKhmerST workspace is ready at $dataset_root."
echo "Review its README and dataset license before downloading or sharing data."
echo "Activate in a new terminal with: source .venv/bin/activate"
