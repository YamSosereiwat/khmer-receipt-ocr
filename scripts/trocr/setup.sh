#!/usr/bin/env bash
set -euo pipefail

project_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$project_root"

if [[ ! -x .venv/bin/python ]]; then
    echo "Creating .venv..."
    python3 -m venv .venv
fi

# shellcheck disable=SC1091
source .venv/bin/activate
echo "Installing shared and TrOCR dependencies..."
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install torch transformers timm

echo "Setup finished. Activate in a new terminal with: source .venv/bin/activate"
echo "For GPU support, install the PyTorch build matching your CUDA environment."
