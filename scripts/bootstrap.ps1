$ErrorActionPreference = "Stop"
python -m venv .venv
. .\.venv\Scripts\Activate.ps1
pip install -U pip
try { pip install -e ".[dev,fpylll]" } catch { pip install -e ".[dev]" }
Write-Host "ready: run 'pytest' and 'sf_smartcanary demo'"
