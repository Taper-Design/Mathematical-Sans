#!/usr/bin/env bash
set -euo pipefail

sources_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd -- "$sources_dir/.."

build_python=".venv-build/bin/python"
fontmake=".venv-fontmake/bin/fontmake"
if [[ ! -x "$build_python" || ! -x "$fontmake" ]]; then
  echo "Set up .venv-build and .venv-fontmake according to README.md." >&2
  exit 1
fi

exec "$build_python" "$sources_dir/build.py" --fontmake "$fontmake" "$@"
