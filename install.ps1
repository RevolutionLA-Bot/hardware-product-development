param(
    [string]$Target = (Join-Path $HOME ".workbuddy\skills")
)

$ErrorActionPreference = "Stop"
$Source = Split-Path -Parent $MyInvocation.MyCommand.Path
$Dest = Join-Path $Target "hardware-product-development"

New-Item -ItemType Directory -Force -Path $Dest | Out-Null
Copy-Item -Path (Join-Path $Source "SKILL.md") -Destination $Dest -Force
Copy-Item -Path (Join-Path $Source "references") -Destination $Dest -Recurse -Force
Copy-Item -Path (Join-Path $Source "scripts") -Destination $Dest -Recurse -Force
Copy-Item -Path (Join-Path $Source "assets") -Destination $Dest -Recurse -Force

Write-Host "Installed to $Dest"
Write-Host "Restart or reload your agent runtime to pick up the skill."