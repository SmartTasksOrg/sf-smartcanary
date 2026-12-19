#!/usr/bin/env bash
set -euo pipefail
python3 -m venv .venv && . .venv/bin/activate
pip install -U pip
pip install -e ".[dev,fpylll]" || pip install -e ".[dev]"
echo "ready: run 'pytest' and 'sf_smartcanary demo'"
