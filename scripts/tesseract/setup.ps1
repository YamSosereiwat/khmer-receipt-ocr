$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location $projectRoot

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    Write-Host "Creating .venv..."
    python -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw "Could not create .venv. Install Python 3.10+ first." }
}

. .\.venv\Scripts\Activate.ps1
Write-Host "Installing Tesseract OCR Python dependencies..."
python -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw "Could not upgrade pip." }
python -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw "Could not install requirements.txt." }

if (Get-Command tesseract -ErrorAction SilentlyContinue) {
    Write-Host "Tesseract executable found."
    $languages = & tesseract --list-langs 2>&1
    if ($languages -match "(?m)^\s*khm\s*$") {
        Write-Host "Khmer 'khm' traineddata found."
    } else {
        Write-Warning "Tesseract is installed, but 'khm' traineddata is missing. Add khm.traineddata to Tesseract's tessdata directory."
    }
} else {
    Write-Warning "Tesseract was not found on PATH. Install the system Tesseract OCR application."
}

Write-Host "Setup finished. To activate in your terminal, run: .\.venv\Scripts\Activate.ps1"
