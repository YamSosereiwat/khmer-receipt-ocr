#!/usr/bin/env bash
set -euo pipefail

project_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$project_root"
model_root="$project_root/models/anaksor_ocr"
mkdir -p "$model_root"

if [[ ! -x .venv/bin/python ]]; then
    if [[ -e .venv ]]; then
        echo "The existing .venv is not a Bash virtual environment. Remove it manually before setup." >&2
        exit 1
    fi
    echo "Creating .venv..."
    python3 -m venv .venv
fi

if ! .venv/bin/python -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)'; then
    echo "Anaksor OCR requires Python 3.11 or newer." >&2
    exit 1
fi

# shellcheck disable=SC1091
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install torch torchvision pillow huggingface_hub safetensors jiwer
python -m pip install 'anaksor-ocr[torch]'

export ANAKSOR_WEIGHTS_DIR="$model_root"
python -c "import os; from pathlib import Path; from huggingface_hub import hf_hub_download; from anaksor.models import HF_REPO, HF_REVISION, load_spec; root = Path(os.environ['ANAKSOR_WEIGHTS_DIR']); root.mkdir(parents=True, exist_ok=True); [hf_hub_download(repo_id=HF_REPO, filename=spec.weights_file, revision=spec.revision or HF_REVISION, local_dir=str(root)) for spec in (load_spec('det-repvit-dbpp-v1'), load_spec('rec-svtrv2-v4'))]"

echo "Anaksor OCR setup finished. Weights: $model_root"
echo "Activate in a new terminal with: source .venv/bin/activate"
