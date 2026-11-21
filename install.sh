#!/usr/bin/env bash
set -euo pipefail

src="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
target="${1:-$HOME/.workbuddy/skills}"
dest="$target/hardware-product-development"

mkdir -p "$dest"
cp -R "$src/SKILL.md" "$src/references" "$src/scripts" "$src/assets" "$dest/"

echo "Installed to $dest"
echo "Restart or reload your agent runtime to pick up the skill."