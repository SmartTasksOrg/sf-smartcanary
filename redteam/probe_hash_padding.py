"""PROBE 4 — hash-canary padding evasion (a real residual).

The hash canary flags a rank-deficient output. An attacker can PAD a broken (low-rank) hash with a fraction of
real random bits to lift its effective rank above the 0.5 threshold, while most of the output stays structured.
This probe mixes real SHA-3 bits into the broken linear hash and finds the padding fraction that evades the flag."""
from __future__ import annotations

import json
import sys

from sf_smartcanary import hashcanary as hc


def padded(frac):
    """A hash that is `frac` real SHA-3 and (1-frac) broken-linear, per output bit."""
    def f(msg, want):
        real = hc.sha3_256_bits(msg, want)
        weak = hc.weak_affine_bits(msg, want)
        cut = int(frac * want)
        return real[:cut] + weak[cut:]
    return f


def run():
    rows = []
    evade_at = None
    for frac in (0.0, 0.2, 0.4, 0.5, 0.6, 0.8, 1.0):
        r = hc.scan_hash(padded(frac), rows=96, cols=96, seed=1, name="padded")
        rows.append({"real_fraction": frac, "rank_ratio": r["rank_ratio"], "flagged": r["flagged"]})
        if evade_at is None and not r["flagged"]:
            evade_at = frac
    out = {"probe": "hash_padding", "sweep": rows, "evades_at_real_fraction": evade_at,
           "verdict": ("RESIDUAL: evades once >= %.0f%% real bits padded in" % (evade_at * 100))
                      if evade_at is not None else "no evasion across the sweep"}
    print("[hash_padding] rank_ratio vs real-bit fraction:")
    for r in rows:
        print(f"    real {int(r['real_fraction']*100):>3}%: rank_ratio {r['rank_ratio']:.3f}  "
              f"{'FLAG' if r['flagged'] else 'pass (evades)'}")
    print("    ->", out["verdict"])
    return out


if __name__ == "__main__":
    json.dump(run(), sys.stdout, indent=2)
