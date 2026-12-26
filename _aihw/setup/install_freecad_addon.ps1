$ErrorActionPreference = "Stop"

$Here = Split-Path -Parent $PSScriptRoot
$Root = Split-Path -Parent $Here
$Src = Join-Path $Root "_toolchain\tools\freecad-mcp\addon\FreeCADMCP"
$Dst = Join-Path $env:APPDATA "FreeCAD\v1-1\Mod\FreeCADMCP"

if (-not (Test-Path $Src)) {
    throw "FreeCADMCP addon source not found: $Src"
}

if (Test-Path $Dst) {
    Write-Host "FreeCAD MCP addon already installed: $Dst"
    Write-Host "If you want to refresh it, remove the folder and rerun this script."
    exit 0
}

New-Item -ItemType Directory -Force -Path (Split-Path -Parent $Dst) | Out-Null
Copy-Item -Recurse -Force $Src $Dst
Write-Host "Installed FreeCAD MCP addon to: $Dst"
Write-Host "Next: restart FreeCAD when convenient, choose the 'MCP Addon' workbench, and click 'Start RPC Server'."
Write-Host "This script does not restart FreeCAD."