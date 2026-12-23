#!/usr/bin/env bash
# 只读环境体检：打印版本与关键路径，不安装、不启动、不关闭任何程序。
# 用法：bash env/verify-env.sh
# 说明：缺项不算失败，本脚本永远返回 0；请人工（或让 Agent）按输出判断缺什么。

hr() { printf '\n== %s ==\n' "$1"; }
have() { command -v "$1" >/dev/null 2>&1; }
ver() { if have "$1"; then printf '  %-14s %s\n' "$1" "$("$1" $2 2>&1 | head -1)"; else printf '  %-14s %s\n' "$1" "MISSING"; fi; }

hr "runtime"
ver python --version
ver node --version
ver npm --version
ver git --version
ver gh --version
ver uv --version
ver uvx --version

hr "嘉立创EDA (lceda-pro / easyeda-pro)"
if have lceda-pro; then
  printf '  %s\n' "$(lceda-pro --help 2>&1 | awk 'NF{print; exit}')"
  printf '  doctor: %s\n' "$(lceda-pro doctor 2>&1 | tr -d '\n' | cut -c1-160)"
  printf '  mode  : %s\n' "$(lceda-pro mode query 2>&1 | tr -d '\n' | cut -c1-120)"
elif have easyeda-pro; then
  printf '  %s\n' "$(easyeda-pro --help 2>&1 | awk 'NF{print; exit}')"
else
  echo "  MISSING（装桌面专业版：https://lceda.cn/page/download）"
fi

hr "KiCad / FreeCAD（便携版通常不在 PATH，按目录找）"
for d in "$HOME/Desktop/HardWare/_toolchain/tools" "$HOME/Documents" ; do
  [ -d "$d" ] && ls -1 "$d" 2>/dev/null | grep -iE 'kicad|freecad' | sed 's/^/  found: /'
done
if have kicad-cli; then ver kicad-cli --version; else echo "  kicad-cli      MISSING on PATH（便携版用绝对路径）"; fi
if have freecadcmd; then printf '  %-14s %s\n' freecadcmd "$(freecadcmd --version 2>&1 | head -1)"; else echo "  freecadcmd     MISSING on PATH"; fi

hr "ESP-IDF"
if [ -d "$HOME/esp" ]; then
  for n in $(ls -1 "$HOME/esp" 2>/dev/null); do
    echo "  ~/esp/$n"
  done
else
  echo "  MISSING"
fi

hr "_aihw 门禁（可选执行层）"
WS="$HOME/Desktop/HardWare"
if [ -f "$WS/_aihw/bin/hw.py" ]; then
  echo "  found: $WS/_aihw/bin/hw.py"
  echo "  跑一次体检：python -X utf8 \"$WS/_aihw/bin/hw.py\" doctor"
else
  echo "  MISSING（从旧机器拷贝或按 docs/toolchain/_aihw-部署报告_2026-11-21.md 重建）"
fi

hr "仿真器（spice skill 需要其一）"
for s in ngspice ltspice xyce; do
  if have "$s"; then printf '  %-14s OK\n' "$s"; else printf '  %-14s MISSING\n' "$s"; fi
done

hr "skills 目录"
for d in "$HOME/.qoder-cn/skills" "$HOME/.agents/skills" "$HOME/.workbuddy/skills" "$HOME/.claude/skills"; do
  if [ -d "$d" ]; then printf '  %-28s %s 个\n' "$d" "$(ls -1 "$d" 2>/dev/null | wc -l)"; else printf '  %-28s MISSING\n' "$d"; fi
done

hr "结论"
echo "  本脚本只报告，不判定。缺项按 env/README.md 的分步清单补齐，装完再跑一次。"
echo "  记住：工具缺失只降低自动化程度，不降低验证标准。"
