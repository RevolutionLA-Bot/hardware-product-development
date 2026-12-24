#!/usr/bin/env bash
# 用法：source _aihw/setup/env.sh
set -u
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
TOOLS="$ROOT/_toolchain/tools"

KICAD_BIN="$(find "$TOOLS" -maxdepth 4 -type f -name kicad-cli.exe 2>/dev/null | head -1)"
if [ -n "$KICAD_BIN" ]; then
  export KICAD_CLI="$(cygpath -w "$KICAD_BIN" 2>/dev/null || echo "$KICAD_BIN")"
  export PATH="$(dirname "$KICAD_BIN"):$PATH"
  echo "KiCad CLI : $KICAD_CLI"
fi

FREECAD_BIN="$(find "$TOOLS" -maxdepth 5 -type f -name FreeCADCmd.exe 2>/dev/null | head -1)"
if [ -n "$FREECAD_BIN" ]; then
  export FREECAD_CMD="$(cygpath -w "$FREECAD_BIN" 2>/dev/null || echo "$FREECAD_BIN")"
  export PATH="$(dirname "$FREECAD_BIN"):$PATH"
  echo "FreeCADCmd: $FREECAD_CMD"
fi

IDF="$(ls -d "$HOME"/esp/*/esp-idf 2>/dev/null | sort -V | tail -1)"
if [ -n "$IDF" ] && [ -f "$IDF/export.sh" ]; then
  IDF_PATH="$IDF"
  export IDF_PATH
  . "$IDF/export.sh" >/dev/null 2>&1
  echo "ESP-IDF   : $IDF_PATH"
  echo "注意：ESP-IDF 不支持 Git Bash 构建固件，请用 PowerShell 加载 setup/env.ps1" >&2
else
  echo "WARN: ESP-IDF 未找到，固件构建不可用（PCB/外壳不受影响）" >&2
fi

echo "硬件工具链已加载。"