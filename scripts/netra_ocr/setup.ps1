$ErrorActionPreference = "Stop"

if (-not $PSScriptRoot) {
    throw "Run this script as a .ps1 file (e.g., .\scripts\netra_ocr\setup.ps1)."
}

$projectRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location $projectRoot

$modelRoot = Join-Path $projectRoot "models\netra_ocr"
New-Item -ItemType Directory -Force -Path $modelRoot | Out-Null

$python = Join-Path $projectRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    if (Test-Path ".venv") {
        throw "The existing .venv is not a Windows virtual environment. Remove it manually before setup."
    }
    Write-Host "Creating .venv..."
    if (Get-Command python -ErrorAction SilentlyContinue) {
        python -m venv .venv
    } elseif (Get-Command py -ErrorAction SilentlyContinue) {
        py -3 -m venv .venv
    } else {
        throw "Could not create .venv. Install Python 3.10+ first."
    }
    if ($LASTEXITCODE -ne 0) { throw "Could not create .venv." }
}

& $python -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw "Could not upgrade pip." }

if (Test-Path "requirements.txt") {
    & $python -m pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) { throw "Could not install shared requirements." }
}

& $python -m pip install torch torchvision pillow huggingface_hub safetensors jiwer
if ($LASTEXITCODE -ne 0) { throw "Could not install Netra-OCR dependencies." }

& $python -m pip install "netra-ocr[cpu] @ git+https://github.com/netra-ai-lab/Netra-OCR.git"
if ($LASTEXITCODE -ne 0) { throw "Could not install Netra-OCR from GitHub." }

Write-Host "Netra-OCR setup finished. Target folder: $modelRoot" -ForegroundColor Green
Write-Host "Activate in a new terminal with: .\.venv\Scripts\Activate.ps1"