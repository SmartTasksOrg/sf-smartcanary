"""PROBE 1 — basis-invariance (the core defense).

Attacker goal: hide a known-weak lattice's short vector by presenting a different, messy basis of the SAME lattice,
so SmartCanary reads it as rigid (weakness < 1) and no pressure reaches IAIso.

Why it should fail: SmartCanary REDUCES the basis before scoring. Reduction recovers the lattice geometry, which
is a property of the lattice, not of the basis you hand in. So re-basing should leave the weakness essentially
unchanged. This probe measures that empirically over many random re-bases."""
from __future__ import annotations

import json
import sys

from sf_smartcanary.detector import scan
from sf_smartcanary.constructions import planted_usvp
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from rt_util import random_unimodular_rebasis, to_int2d  # noqa: E402


def run(trials=25):
    base = planted_usvp(40, 8.0, 1.0, 101)
    base_w = scan(base).weakness
    ws = []
    for s in range(trials):
        B = to_int2d(random_unimodular_rebasis(base, ops=60, seed=1000 + s))
        ws.append(scan(B).weakness)
    flagged = sum(1 for w in ws if w >= 1.0)
    out = {"probe": "basis_invariance", "original_weakness": round(base_w, 4),
           "rebased_min": round(min(ws), 4), "rebased_max": round(max(ws), 4),
           "rebased_mean": round(sum(ws) / len(ws), 4), "trials": trials,
           "flagged_after_rebasing": flagged,
           "verdict": "DEFENSE HOLDS" if flagged == trials else "EVASION POSSIBLE"}
    print(f"[basis_invariance] original weakness {base_w:.3f}; after {trials} random re-bases: "
          f"min {min(ws):.3f} / mean {sum(ws)/len(ws):.3f} / max {max(ws):.3f}; "
          f"flagged {flagged}/{trials} -> {out['verdict']}")
    return out


if __name__ == "__main__":
    json.dump(run(), sys.stdout, indent=2)
