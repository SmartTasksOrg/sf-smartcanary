#!/usr/bin/env bash
set -euo pipefail
python ports/conformance/gen_expected.py
echo "conformance vectors regenerated - compare across ports"
