#!/usr/bin/env bash
set -euo pipefail
python tools/export_spec.py
sf_smartcanary scoreboard --out SCOREBOARD.md || python -m sf_smartcanary scoreboard --out SCOREBOARD.md
python -m build
python -m twine check dist/*
