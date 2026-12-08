#!/usr/bin/env bash
set -euo pipefail

project_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$project_root"
model_root="$project_root/models/netra_ocr"
mkdir -p "$model_root"

if [[ ! -x .venv/bin/python ]]; then
    if [[ -e .venv ]]; then
        echo "The existing .venv is not a Bash virtual environment. Remove it manually before setup." >&2
        exit 1
    fi
    echo "Creating .venv..."
    python3 -m venv .venv
fi

VENV_PY=".venv/bin/python"
"$VENV_PY" -m pip install --upgrade pip

if [[ -f "requirements.txt" ]]; then
    "$VENV_PY" -m pip install -r requirements.txt
fi

"$VENV_PY" -m pip install torch torchvision pillow huggingface_hub safetensors jiwer

if ! "$VENV_PY" -m pip install "netra-ocr[cpu] @ git+https://github.com/netra-ai-lab/Netra-OCR.git"; then
    echo "[cpu] extra not available or failed; retrying base package install..."
    "$VENV_PY" -m pip install "git+https://github.com/netra-ai-lab/Netra-OCR.git"
fi

echo "Netra-OCR setup finished. Target folder: $model_root"
echo "Activate in a new terminal with: source .venv/bin/activate"