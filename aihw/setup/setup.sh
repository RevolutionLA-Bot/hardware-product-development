#!/usr/bin/env bash
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
root="$(cd "$here/.." && pwd)"
venv="$root/.venv"

if [ ! -d "$venv" ]; then
  echo "Creating venv: $venv"
  uv venv "$venv"
fi

py="$venv/bin/python"
[ -x "$py" ] || py="$venv/Scripts/python.exe"

echo "Installing core Python deps..."
uv pip install --python "$py" -r "$here/requirements.txt"

if [ "${1:-}" = "--optional" ]; then
  echo "Installing optional CAD deps..."
  uv pip install --python "$py" -r "$here/requirements-cad.txt"
fi

"$py" "$root/bin/hw.py" doctor