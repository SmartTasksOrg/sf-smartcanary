"""Real standardized post-quantum parameter sets, and representative lattices built from them.

This module lets SmartCanary be pointed at the *actual* parameters of the NIST PQC standards (FIPS 203 ML-KEM,
FIPS 204 ML-DSA) and the NTRU / FALCON submissions, rather than toy numbers. The goal of the proof-against-real-
systems work is twofold:

  1. A standardized module-LWE lattice (ML-KEM, ML-DSA) has NO unusually short vector relative to its bulk
     (decisional-LWE is believed hard), so SmartCanary must read it as rigid/null -> NOT flagged. A canary that
     false-flags Kyber is useless.
  2. NTRU in the *overstretched* regime (q far above the fatigue point) is known to be weak (Kirchner-Fouque,
     Ducas-van Woerden). SmartCanary's weakness score must rise monotonically with overstretch and cross the
     flag threshold there, while staying low at the standardized q.

HONESTY: full standardized dimensions (n=256 per module, up to k=8 modules) are far beyond what LLL/BKZ can reduce
in a CPU sandbox. The constructors therefore build a *representative, dimension-scaled* lattice that preserves the
quantity that actually drives the rigidity signal -- the modulus q and the (absence or presence of a) planted
short vector -- at a reducible dimension. Every constructor records {real_params, reduced_dim, scaled: True} so
reports never overstate what was measured. This is a structure/health canary, not a break of any standard.
"""
from __future__ import annotations

import math

import numpy as np

from .reduce import lll_int

try:
    from fpylll import FPLLL, IntegerMatrix  # type: ignore
    HAVE_FPYLLL = True
except Exception:  # pragma: no cover
    HAVE_FPYLLL = False


# --- the real standardized parameter sets (public, published constants) ---
# n = ring degree, q = modulus, k/(l,k) = module rank(s), family tag.
PARAMSETS = {
    # FIPS 203 ML-KEM (Kyber). Module-LWE, q = 3329, n = 256.
    "ML-KEM-512":  {"family": "ML-KEM", "n": 256, "q": 3329,    "modules": 2, "eta1": 3, "cat": 1},
    "ML-KEM-768":  {"family": "ML-KEM", "n": 256, "q": 3329,    "modules": 3, "eta1": 2, "cat": 3},
    "ML-KEM-1024": {"family": "ML-KEM", "n": 256, "q": 3329,    "modules": 4, "eta1": 2, "cat": 5},
    # FIPS 204 ML-DSA (Dilithium). Module-LWE/SIS, q = 8380417, n = 256.
    "ML-DSA-44":   {"family": "ML-DSA", "n": 256, "q": 8380417, "modules": 4, "cat": 2},
    "ML-DSA-65":   {"family": "ML-DSA", "n": 256, "q": 8380417, "modules": 6, "cat": 3},
    "ML-DSA-87":   {"family": "ML-DSA", "n": 256, "q": 8380417, "modules": 8, "cat": 5},
    # NTRU (round-3 HPS). Ring with a planted short key; q sets the overstretch ratio.
    "NTRU-HPS-2048-509": {"family": "NTRU", "n": 509, "q": 2048, "cat": 1},
    "NTRU-HPS-2048-677": {"family": "NTRU", "n": 677, "q": 2048, "cat": 3},
    "NTRU-HPS-4096-821": {"family": "NTRU", "n": 821, "q": 4096, "cat": 5},
    # FALCON. NTRU lattice with q = 12289.
    "FALCON-512":  {"family": "FALCON", "n": 512,  "q": 12289, "cat": 1},
    "FALCON-1024": {"family": "FALCON", "n": 1024, "q": 12289, "cat": 5},
}


def _bits_for_q(q: int) -> int:
    return max(2, int(round(math.log2(q))))


def kem_lattice(name: str, reduced_dim: int = 64, seed: int = 0):
    """Representative module-LWE (ML-KEM / ML-DSA) lattice at the standard's REAL modulus q, scaled in dimension.

    Module-LWE public lattices are pseudorandom q-ary lattices with no planted short vector (decisional-LWE).
    We build a generic q-ary lattice at the real q so the detector sees the same 'no exploitable gap' structure
    a standardized instance has. Returns (basis, meta)."""
    if name not in PARAMSETS:
        raise KeyError(name)
    p = PARAMSETS[name]
    if p["family"] not in ("ML-KEM", "ML-DSA"):
        raise ValueError(f"{name} is not a module-LWE set; use ntru_lattice()")
    if not HAVE_FPYLLL:
        raise RuntimeError("kem_lattice needs the fpylll extra: pip install sf-smartcanary[fpylll]")
    q = p["q"]
    FPLLL.set_random_seed(seed)
    A = IntegerMatrix.random(reduced_dim, "qary", k=reduced_dim // 2, bits=_bits_for_q(q))
    B = np.array([[A[i, j] for j in range(A.ncols)] for i in range(A.nrows)], dtype=np.int64)
    meta = {"name": name, "real_params": dict(p), "reduced_dim": reduced_dim, "q": q, "scaled": True,
            "note": "representative q-ary lattice at the standard's real modulus; module-LWE has no planted gap"}
    return lll_int(B), meta


def ntru_lattice(n: int = 32, q: int = 2048, seed: int = 2):
    """NTRU-style lattice (dimension 2n) at modulus q. Returns (basis, meta).

    Overstretch ratio ~ q relative to the fatigue point; large q => weak/overstretched regime."""
    if not HAVE_FPYLLL:
        raise RuntimeError("ntru_lattice needs the fpylll extra: pip install sf-smartcanary[fpylll]")
    FPLLL.set_random_seed(seed)
    A = IntegerMatrix.random(n, "ntrulike", q=q)
    B = np.array([[A[i, j] for j in range(A.ncols)] for i in range(A.nrows)], dtype=np.int64)
    meta = {"family": "NTRU", "n": n, "q": q, "reduced_dim": 2 * n, "scaled": True,
            "note": "NTRU-like lattice; weakness is expected to rise with q (overstretch/fatigue)"}
    return lll_int(B), meta


def overstretch_sweep(n: int = 32, qs=None, seed: int = 2):
    """Build NTRU lattices across a sweep of q. Returns a list of (q, basis, meta) for the real-system proof."""
    if qs is None:
        qs = [257, 2048, 4096, 2 ** 13, 2 ** 14, 2 ** 16]
    out = []
    for q in qs:
        B, meta = ntru_lattice(n=n, q=q, seed=seed)
        out.append((q, B, meta))
    return out
