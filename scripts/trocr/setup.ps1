$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location $projectRoot

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    Write-Host "Creating .venv..."
    python -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw "Could not create .venv. Install Python 3.10+ first." }
}

. .\.venv\Scripts\Activate.ps1
Write-Host "Installing shared and TrOCR dependencies..."
python -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw "Could not upgrade pip." }
python -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw "Could not install shared requirements." }
python -m pip install torch transformers timm
if ($LASTEXITCODE -ne 0) { throw "Could not install TrOCR dependencies." }

Write-Host "Setup finished. To activate in your terminal, run: .\.venv\Scripts\Activate.ps1"
Write-Host "For GPU support, install the PyTorch build matching your CUDA environment."
