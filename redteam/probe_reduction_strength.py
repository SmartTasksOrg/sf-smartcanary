"""PROBE 2 — reduction-strength evasion (a real residual).

SmartCanary's verdict depends on how hard it reduces (LLL vs BKZ-beta). A weakness that only becomes visible under
STRONGER reduction than the deployment uses is a blind spot: an attacker who knows a weak reducer is deployed can
present a lattice whose short vector only surfaces at a higher block size. This probe scans one instance across
block sizes and shows the verdict can flip with reduction strength."""
from __future__ import annotations

import json
import sys

from sf_smartcanary import scoring
from sf_smartcanary.detector import measure
from sf_smartcanary.constructions import planted_usvp


def weakness_at(basis, block):
    prof, eig = measure(basis, bkz_block=block)
    return scoring.score_from_measurements(prof, eig)["weakness"]


def run():
    from sf_smartcanary.constructions import ntru
    rows = []
    # structured (NTRU) instance; sweep reduction strength and watch for a verdict flip
    base = ntru(n=32, q=1024, seed=2)
    for block in (1, 2, 4, 8, 16, 24):
        w = weakness_at(base, block)
        rows.append({"bkz_block": block, "weakness": round(w, 4), "flagged": w >= 1.0})
    flips = (not all(r["flagged"] for r in rows)) and rows[-1]["flagged"]
    all_flag = all(r["flagged"] for r in rows)
    out = {"probe": "reduction_strength", "sweep": rows,
           "verdict": ("RESIDUAL: verdict flips with reduction strength" if flips else
                       ("ROBUST for this class: flagged at every block (LLL..BKZ-24); theoretical residual "
                        "remains for weaknesses that only surface under stronger-than-deployed reduction"
                        if all_flag else "mixed"))}
    print("[reduction_strength] weakness vs bkz_block:")
    for r in rows:
        print(f"    block {r['bkz_block']:>2}: weakness {r['weakness']:.3f}  {'FLAG' if r['flagged'] else 'pass'}")
    print("    ->", out["verdict"])
    return out


if __name__ == "__main__":
    json.dump(run(), sys.stdout, indent=2)
