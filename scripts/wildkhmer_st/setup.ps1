$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location $projectRoot

$datasetRoot = Join-Path $projectRoot "data\external\wildkhmer_st"
$datasetFolders = @(
    $datasetRoot,
    (Join-Path $datasetRoot "images"),
    (Join-Path $datasetRoot "annotations")
)
foreach ($folder in $datasetFolders) {
    New-Item -ItemType Directory -Force -Path $folder | Out-Null
    $keepFile = Join-Path $folder ".gitkeep"
    if (-not (Test-Path $keepFile)) {
        New-Item -ItemType File -Path $keepFile | Out-Null
    }
}

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    Write-Host "Creating .venv..."
    python -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw "Could not create .venv. Install Python 3.10+ first." }
}

. .\.venv\Scripts\Activate.ps1
python -m pip install jiwer
if ($LASTEXITCODE -ne 0) { throw "Could not install jiwer." }

Write-Host "WildKhmerST workspace is ready at data\external\wildkhmer_st."
Write-Host "Review its README and dataset license before downloading or sharing data."
Write-Host "To activate in your terminal, run: .\.venv\Scripts\Activate.ps1"
