"""Load a lattice basis from a file: JSON (list of lists), CSV, or whitespace/space-separated integers."""
from __future__ import annotations

import json
import numpy as np


def load_basis(path):
    with open(path, "r") as f:
        text = f.read().strip()
    # JSON array of arrays
    if text[:1] in "[{":
        data = json.loads(text)
        if isinstance(data, dict):
            data = data.get("basis") or data.get("B") or next(iter(data.values()))
        return np.array([[int(x) for x in row] for row in data], dtype=np.int64)
    # CSV or whitespace rows
    rows = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        sep = "," if "," in line else None
        rows.append([int(float(tok)) for tok in (line.split(sep) if sep else line.split())])
    if not rows:
        raise ValueError("no basis rows found in file")
    n = len(rows[0])
    if any(len(r) != n for r in rows):
        raise ValueError("basis rows have inconsistent length")
    return np.array(rows, dtype=np.int64)
