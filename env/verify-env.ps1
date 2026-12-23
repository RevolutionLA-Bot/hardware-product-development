# 只读环境体检（PowerShell 版）。不安装、不启动、不关闭任何程序。
# 用法：powershell -NoProfile -ExecutionPolicy Bypass -File env\verify-env.ps1
# 注意：PowerShell 抓不到 lceda-pro 的 stdout（官方已知行为），所以下面一律用 | Out-String。

function Section($t) { Write-Host ""; Write-Host "== $t ==" }
function Ver($name, $arg) {
  $c = Get-Command $name -ErrorAction SilentlyContinue
  if ($null -eq $c) { Write-Host ("  {0,-14} MISSING" -f $name); return }
  $out = (& $name $arg 2>&1 | Out-String).Trim().Split("`n")[0]
  Write-Host ("  {0,-14} {1}" -f $name, $out)
}

Section "runtime"
Ver python "--version"
Ver node "--version"
Ver npm "--version"
Ver git "--version"
Ver gh "--version"
Ver uv "--version"
Ver uvx "--version"

Section "嘉立创EDA (lceda-pro / easyeda-pro)"
$eda = @("lceda-pro", "easyeda-pro") | Where-Object { Get-Command $_ -ErrorAction SilentlyContinue } | Select-Object -First 1
if ($eda) {
  Write-Host ("  " + ((& $eda --help 2>&1 | Out-String).Trim().Split("`n")[0]))
  Write-Host ("  doctor: " + ((& $eda doctor 2>&1 | Out-String).Trim() -replace "`r?`n", " "))
  Write-Host ("  mode  : " + ((& $eda mode query 2>&1 | Out-String).Trim() -replace "`r?`n", " "))
} else {
  Write-Host "  MISSING（装桌面专业版：https://lceda.cn/page/download）"
}

Section "KiCad / FreeCAD（便携版通常不在 PATH，按目录找）"
$tools = Join-Path $HOME "Desktop\HardWare\_toolchain\tools"
if (Test-Path $tools) {
  Get-ChildItem $tools -Directory | Where-Object { $_.Name -match 'kicad|freecad' } | ForEach-Object { Write-Host ("  found: " + $_.FullName) }
} else {
  Write-Host "  $tools 不存在"
}
Ver kicad-cli "--version"
Ver freecadcmd "--version"

Section "ESP-IDF"
$esp = Join-Path $HOME "esp"
if (Test-Path $esp) { Get-ChildItem $esp | ForEach-Object { Write-Host ("  ~/esp/" + $_.Name) } } else { Write-Host "  MISSING" }

Section "_aihw 门禁（可选执行层）"
$hw = Join-Path $HOME "Desktop\HardWare\_aihw\bin\hw.py"
if (Test-Path $hw) {
  Write-Host ("  found: " + $hw)
  Write-Host "  跑一次体检：python -X utf8 `"$hw`" doctor"
} else {
  Write-Host "  MISSING（从旧机器拷贝或按 docs/toolchain/_aihw-部署报告_2026-11-21.md 重建）"
}

Section "仿真器（spice skill 需要其一）"
foreach ($s in @("ngspice", "ltspice", "xyce")) {
  if (Get-Command $s -ErrorAction SilentlyContinue) { Write-Host ("  {0,-14} OK" -f $s) } else { Write-Host ("  {0,-14} MISSING" -f $s) }
}

Section "skills 目录"
foreach ($d in @("$HOME\.qoder-cn\skills", "$HOME\.agents\skills", "$HOME\.workbuddy\skills", "$HOME\.claude\skills")) {
  if (Test-Path $d) {
    $n = (Get-ChildItem $d -Directory -ErrorAction SilentlyContinue).Count
    Write-Host ("  {0,-28} {1} 个" -f $d, $n)
  } else { Write-Host ("  {0,-28} MISSING" -f $d) }
}

Section "结论"
Write-Host "  本脚本只报告，不判定。缺项按 env/README.md 的分步清单补齐，装完再跑一次。"
Write-Host "  记住：工具缺失只降低自动化程度，不降低验证标准。"
