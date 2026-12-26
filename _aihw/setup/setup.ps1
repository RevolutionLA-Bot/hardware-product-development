param(
    [switch]$Optional
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Venv = Join-Path $Root ".venv"
$Py = Join-Path $Venv "Scripts\python.exe"

if (-not (Test-Path $Venv)) {
    Write-Host "Creating venv: $Venv"
    uv venv $Venv
}

Write-Host "Installing core Python deps..."
uv pip install --python $Py -r (Join-Path $PSScriptRoot "requirements.txt")

if ($Optional) {
    Write-Host "Installing optional CAD deps (numpy/trimesh/shapely)..."
    uv pip install --python $Py -r (Join-Path $PSScriptRoot "requirements-cad.txt")
}

Write-Host "Running doctor..."
& $Py (Join-Path $Root "bin\hw.py") doctor