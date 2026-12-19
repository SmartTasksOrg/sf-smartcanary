"""Benchmark lattice constructions for the scoreboard and the demo.

Secure constructions (q-ary / uniform) should read rigid/null. Weak constructions (planted uSVP gap, sparse
secret, overstretched NTRU) should flag. The planted ones are numpy-only; q-ary and NTRU need the fpylll extra.
"""
from __future__ import annotations

import numpy as np

try:
    from fpylll import FPLLL, IntegerMatrix  # type: ignore
    HAVE_FPYLLL = True
except Exception:  # pragma: no cover
    HAVE_FPYLLL = False

from .reduce import _np_lll, lll_int


def planted_usvp(n=64, gap=8.0, density=1.0, seed=0):
    """Unique-SVP with a known planted shortest vector (density = fraction of nonzero coords). numpy-only."""
    rng = np.random.default_rng(seed)
    v = np.zeros(n, dtype=np.int64)
    k = max(2, int(density * n))
    idx = rng.choice(n, size=k, replace=False)
    v[idx] = rng.choice([-1, 1], size=k)
    v[0] = 1
    tau = float(np.linalg.norm(v))
    q = int(np.ceil(gap * tau)) + 1
    B = np.zeros((n, n), dtype=np.int64)
    B[0] = v
    for i in range(1, n):
        B[i, i] = q
    for _ in range(6 * n):
        i, j = rng.integers(0, n, size=2)
        if i != j:
            B[i] += int(rng.integers(-2, 3)) * B[j]
    return lll_int(B)


def qary(n=64, bits=20, seed=1):
    """Generic q-ary lattice (ML-KEM / SVP-challenge style). Needs fpylll."""
    if not HAVE_FPYLLL:
        raise RuntimeError("qary construction needs the fpylll extra: pip install sf_smartcanary[fpylll]")
    FPLLL.set_random_seed(seed)
    A = IntegerMatrix.random(n, "qary", k=n // 2, bits=bits)
    return np.array([[A[i, j] for j in range(A.ncols)] for i in range(A.nrows)], dtype=np.int64)


def ntru(n=32, q=257, seed=2):
    """NTRU-like lattice (dimension 2n). Large q = overstretched = the fatigue regime. Needs fpylll."""
    if not HAVE_FPYLLL:
        raise RuntimeError("ntru construction needs the fpylll extra: pip install sf_smartcanary[fpylll]")
    FPLLL.set_random_seed(seed)
    A = IntegerMatrix.random(n, "ntrulike", q=q)
    return np.array([[A[i, j] for j in range(A.ncols)] for i in range(A.nrows)], dtype=np.int64)


def benchmark_set():
    """Return a list of (name, expected_label, basis) across secure and weak constructions.
    q-ary / NTRU entries are included only when fpylll is available."""
    items = []
    if HAVE_FPYLLL:
        items.append(("qary secure (ML-KEM style, bits=20)", "secure", qary(64, 20, 1)))
        items.append(("qary secure (bits=30)", "secure", qary(64, 30, 3)))
        items.append(("NTRU normal q=257", "ref", ntru(32, 257, 2)))
        items.append(("NTRU overstretched q=2^14", "weak", ntru(32, 2 ** 14, 2)))
    items.append(("uSVP large gap (planted)", "weak", planted_usvp(64, 8.0, 1.0, 11)))
    items.append(("uSVP sparse secret", "weak", planted_usvp(64, 4.0, 0.12, 21)))
    return items
