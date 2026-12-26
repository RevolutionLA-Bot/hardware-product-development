# 用法（必须点号加载，环境变量才会留在当前会话）：
#   . C:\Users\LA-GPT\Desktop\HardWare\_aihw\setup\env.ps1
$root = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path))
$toolchain = Join-Path $root '_toolchain\tools'

# 从 Git Bash 启动 PowerShell 时会继承 MSYSTEM，ESP-IDF 会拒绝初始化
if ($env:MSYSTEM) { Remove-Item Env:MSYSTEM -ErrorAction SilentlyContinue }
if ($env:MSYS) { Remove-Item Env:MSYS -ErrorAction SilentlyContinue }

$kicad = Get-ChildItem (Join-Path $toolchain 'KiCad-*\bin\kicad-cli.exe') -ErrorAction SilentlyContinue |
    Select-Object -First 1
if ($kicad) {
    $env:KICAD_CLI = $kicad.FullName
    $env:PATH = "$($kicad.DirectoryName);$env:PATH"
    Write-Host "KiCad CLI : $($kicad.FullName)"
}

$freecad = Get-ChildItem (Join-Path $toolchain 'FreeCAD-*\FreeCAD_*\bin\FreeCADCmd.exe') -ErrorAction SilentlyContinue |
    Select-Object -First 1
if ($freecad) {
    $env:FREECAD_CMD = $freecad.FullName
    Write-Host "FreeCADCmd: $($freecad.FullName)"
}

$idf = Get-ChildItem (Join-Path $HOME 'esp\*\esp-idf') -Directory -ErrorAction SilentlyContinue |
    Sort-Object Name -Descending | Select-Object -First 1
if ($idf -and (Test-Path (Join-Path $idf.FullName 'export.ps1'))) {
    # 全局 Python 的版本常与 ESP-IDF 安装时不一致，显式指向已装好的虚拟环境
    if (-not $env:IDF_PYTHON_ENV_PATH) {
        $ver = $idf.Parent.Name.TrimStart('v')
        $envDir = Get-ChildItem (Join-Path $HOME '.espressif\python_env') -Directory -ErrorAction SilentlyContinue |
            Where-Object { $_.Name -like "idf$($ver.Substring(0,3))*_env" } |
            Sort-Object Name -Descending | Select-Object -First 1
        if ($envDir) { $env:IDF_PYTHON_ENV_PATH = $envDir.FullName }
    }
    . (Join-Path $idf.FullName 'export.ps1') | Out-Null
    Write-Host "ESP-IDF   : $($idf.FullName) ($($idf.Parent.Name))"
} else {
    Write-Warning 'ESP-IDF 未找到，固件构建不可用（PCB/外壳不受影响）'
}

Write-Host '硬件工具链已加载。'