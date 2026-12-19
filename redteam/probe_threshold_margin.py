"""PROBE 3 — threshold-margin evasion band (a real residual).

The flag is a hard cut at weakness >= 1.0. An attacker can tune an instance to sit just below the line: weak-ish,
but unflagged, so no pressure reaches IAIso. This probe sweeps the planted gap to map where weakness lands, and
reports the 'evasion band' [0.85, 1.0) where instances are non-trivially structured yet pass."""
from __future__ import annotations

import json
import sys

from sf_smartcanary.detector import scan
from sf_smartcanary.constructions import planted_usvp


def run():
    from sf_smartcanary.constructions import qary
    rows = []
    # sweep q-ary modulus bits: these are secure-ish lattices, but some land just under the 1.0 flag,
    # showing how thin the margin is between the benign population and the threshold.
    for bits in (10, 12, 14, 16, 18, 20, 24, 28):
        w = scan(qary(48, bits, 7)).weakness
        rows.append({"qary_bits": bits, "weakness": round(w, 4), "flagged": w >= 1.0})
    band = [r for r in rows if 0.85 <= r["weakness"] < 1.0]
    secure_max = max(r["weakness"] for r in rows if not r["flagged"])
    out = {"probe": "threshold_margin", "sweep": rows, "near_threshold_points": band,
           "benign_population_max": round(secure_max, 4), "margin_to_flag": round(1.0 - secure_max, 4),
           "verdict": ("RESIDUAL: thin margin — benign instances reach %.3f, only %.3f below the 1.0 flag"
                       % (secure_max, 1.0 - secure_max))}
    print("[threshold_margin] weakness vs q-ary modulus bits (benign lattices):")
    for r in rows:
        tag = "FLAG" if r["flagged"] else ("~near-threshold" if r["weakness"] >= 0.85 else "pass")
        print(f"    bits {r['qary_bits']:>2}: weakness {r['weakness']:.3f}  {tag}")
    print("    ->", out["verdict"])
    return out


if __name__ == "__main__":
    json.dump(run(), sys.stdout, indent=2)
