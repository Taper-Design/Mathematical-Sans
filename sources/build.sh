#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
python3 sources/build_from_ufo.py "$@"
