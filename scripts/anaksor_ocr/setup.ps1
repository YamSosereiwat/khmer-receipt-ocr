$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location $projectRoot
$modelRoot = Join-Path $projectRoot "models\anaksor_ocr"
New-Item -ItemType Directory -Force -Path $modelRoot | Out-Null

$python = Join-Path $projectRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    if (Test-Path ".venv") {
        throw "The existing .venv is not a Windows virtual environment. Remove it manually before setup."
    }
    Write-Host "Creating .venv..."
    python -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw "Could not create .venv. Install Python 3.11+ first." }
}

& $python -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)"
if ($LASTEXITCODE -ne 0) { throw "Anaksor OCR requires Python 3.11 or newer." }
& $python -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw "Could not upgrade pip." }
& $python -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw "Could not install shared requirements." }
& $python -m pip install torch torchvision pillow huggingface_hub safetensors jiwer
if ($LASTEXITCODE -ne 0) { throw "Could not install Anaksor OCR dependencies." }
& $python -m pip install 'anaksor-ocr[torch]'
if ($LASTEXITCODE -ne 0) { throw "Could not install Anaksor OCR." }

$env:ANAKSOR_WEIGHTS_DIR = $modelRoot
& $python -c "import os; from pathlib import Path; from huggingface_hub import hf_hub_download; from anaksor.models import HF_REPO, HF_REVISION, load_spec; root = Path(os.environ['ANAKSOR_WEIGHTS_DIR']); root.mkdir(parents=True, exist_ok=True); [hf_hub_download(repo_id=HF_REPO, filename=spec.weights_file, revision=spec.revision or HF_REVISION, local_dir=str(root)) for spec in (load_spec('det-repvit-dbpp-v1'), load_spec('rec-svtrv2-v4'))]"
if ($LASTEXITCODE -ne 0) { throw "Could not download Anaksor OCR weights." }

Write-Host "Anaksor OCR setup finished. Weights: $modelRoot"
Write-Host "Activate in a new terminal with: .\.venv\Scripts\Activate.ps1"
