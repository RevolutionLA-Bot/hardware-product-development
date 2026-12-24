#!/usr/bin/env bash
set -euo pipefail

src="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
target="${1:-$HOME/.workbuddy/skills}"
dest="$target/hardware-product-development"

mkdir -p "$dest"
cp -R "$src/SKILL.md" "$src/references" "$src/scripts" "$src/assets" "$dest/"

echo "Installed to $dest"

if [ -d "$src/hardware-copilot" ]; then
  dest2="$target/hardware-copilot"
  mkdir -p "$dest2"
  cp -R "$src/hardware-copilot/SKILL.md" "$dest2/"
  for d in references scripts templates; do
    [ -d "$src/hardware-copilot/$d" ] && cp -R "$src/hardware-copilot/$d" "$dest2/"
  done
  echo "Installed to $dest2"
fi

if [ -d "$src/skills/lceda-pro" ]; then
  dest3="$target/lceda-pro"
  mkdir -p "$dest3"
  cp -R "$src/skills/lceda-pro/SKILL.md" "$dest3/"
  if [ -d "$src/skills/lceda-pro/references" ]; then
    cp -R "$src/skills/lceda-pro/references" "$dest3/"
  fi
  echo "Installed to $dest3"
fi

if [ -d "$src/skills/ai-hardware-project" ]; then
  dest4="$target/ai-hardware-project"
  mkdir -p "$dest4"
  cp -R "$src/skills/ai-hardware-project/SKILL.md" "$dest4/"
  if [ -d "$src/skills/ai-hardware-project/references" ]; then
    cp -R "$src/skills/ai-hardware-project/references" "$dest4/"
  fi
  echo "Installed to $dest4"
fi

echo "Restart or reload your agent runtime to pick up the skill."
echo "Qoder 用户请把目标目录传成 ~/.qoder-cn/skills；官方 easyeda-cli 的安装见 skills/README.md。"