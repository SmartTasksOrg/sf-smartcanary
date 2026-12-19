"""Export the scoring contract and conformance vectors from the Python reference implementation.

Writes:
  spec/rigidity-spec.json        -- the constants + the algorithm description (the contract every port implements)
  spec/conformance-vectors.json  -- (profile, eigenvalues) -> expected report, generated from real instances

Run: python tools/export_spec.py   (needs numpy; needs the fpylll extra for the q-ary secure vectors)
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))

from sf_smartcanary import scoring              # noqa: E402
from sf_smartcanary.detector import measure      # noqa: E402
from sf_smartcanary.constructions import planted_usvp, benchmark_set  # noqa: E402

SPEC = {
    "name": "sf_smartcanary-rigidity",
    "spec_version": scoring.SPEC_VERSION,
    "summary": "Score a reduced lattice basis for exploitable structure (deviation from rigidity).",
    "inputs": {
        "profile": "list of log||b*_i|| of a REDUCED basis (log-GSO profile), length n",
        "eigenvalues": "ascending list of positive eigenvalues of the reduced basis's Gram matrix, length n",
    },
    "constants": scoring.constants(),
    "algorithm": [
        "fit a line to profile vs index; kink = max|residual| / max(|profile[0]-profile[-1]|, eps)",
        "fit a line to profile[1:]; b1_out = (intercept2 - profile[0]) / max(|profile[0]-profile[-1]|, eps)  [stable; >=1.1.0]",
        "lam = positive eigenvalues ascending; med = median(lam); spike = lam[-1]/med",
        "r_stat = mean nearest-neighbour spacing ratio of sorted log(lam) (None if < 3 gaps)",
        "spike_term = spike/spike_floor if spike>spike_floor else 0",
        "weakness = max(b1_out/b1_scale, kink/kink_scale, spike_term)",
        "flagged = weakness >= flag_threshold",
    ],
    "note": "A weakness canary / distinguisher, not a break. A passing score is not a proof of security.",
}


def build_vectors():
    # Broadened conformance set: weak (planted) + secure q-ary (two bit sizes) + overstretched NTRU + a small-dim
    # edge case. More vectors across more regimes harden cross-language float agreement (all ports match to 1e-6).
    cases = [("usvp_gap", planted_usvp(40, 8.0, 1.0, 101)),
             ("usvp_sparse", planted_usvp(40, 4.0, 0.12, 102)),
             ("usvp_small_dim", planted_usvp(12, 6.0, 1.0, 103))]  # edge: small dimension
    secure_seen = 0
    for name, expect, basis in benchmark_set():
        if expect == "secure" and secure_seen < 2:
            cases.append(("secure_%s_%d" % (name.split()[0], secure_seen), basis))
            secure_seen += 1
        elif expect == "weak" and "NTRU" in name:
            cases.append(("ntru_overstretched", basis))
    vectors = []
    for name, basis in cases:
        profile, eig = measure(basis)
        expected = scoring.score_from_measurements(profile, eig)
        # full precision so every port computes on identical inputs (conformance to 1e-6)
        vectors.append({"name": name,
                        "profile": [float(p) for p in profile],
                        "eigenvalues": [float(e) for e in eig],
                        "expected": expected})
    return vectors


def write_flat(vectors, path):
    """A whitespace-delimited fixture every port can read without a JSON library.
    One vector per block, blank-line separated; `null` encodes a missing float."""
    def fmt(v):
        return "null" if v is None else repr(v)
    lines = []
    for v in vectors:
        e = v["expected"]
        lines.append("NAME " + v["name"])
        lines.append("PROFILE " + " ".join(repr(x) for x in v["profile"]))
        lines.append("EIG " + " ".join(repr(x) for x in v["eigenvalues"]))
        lines.append("KINK " + fmt(e["kink"]))
        lines.append("B1OUT " + fmt(e["b1_out"]))
        lines.append("SPIKE " + fmt(e["spike"]))
        lines.append("R " + fmt(e["r_stat"]))
        lines.append("WEAKNESS " + fmt(e["weakness"]))
        lines.append("FLAGGED " + ("1" if e["flagged"] else "0"))
        lines.append("")
    with open(path, "w") as f:
        f.write("\n".join(lines))


def main():
    spec_dir = os.path.join(HERE, "..", "spec")
    os.makedirs(spec_dir, exist_ok=True)
    vectors = build_vectors()
    with open(os.path.join(spec_dir, "rigidity-spec.json"), "w") as f:
        json.dump(SPEC, f, indent=2)
    with open(os.path.join(spec_dir, "conformance-vectors.json"), "w") as f:
        json.dump({"spec_version": scoring.SPEC_VERSION, "vectors": vectors}, f, indent=2)
    write_flat(vectors, os.path.join(spec_dir, "conformance-vectors.txt"))
    print("wrote spec/rigidity-spec.json, conformance-vectors.json, conformance-vectors.txt")


if __name__ == "__main__":
    main()
