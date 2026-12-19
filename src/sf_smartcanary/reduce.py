"""Lattice basis reduction. Uses fpylll (LLL + light BKZ) when available for the strongest profile;
falls back to a self-contained numpy LLL so the package works with numpy alone."""
from __future__ import annotations

import math
import numpy as np

try:
    from fpylll import BKZ, FPLLL, GSO, IntegerMatrix, LLL  # type: ignore
    HAVE_FPYLLL = True
except Exception:  # pragma: no cover - optional dependency
    HAVE_FPYLLL = False

# Above this dimension, default double-precision fpylll becomes numerically unstable at crypto moduli
# ("infinite loop in babai"), so reduction switches to the precision-hardened path (mpfr + progressive BKZ).
HARDEN_DIM = 128
# mpfr precisions to escalate through when the default/double path raises.
_MPFR_LADDER = (128, 212, 384)


def _mpfr_prec_for(dim):
    """A safe mpfr precision for a basis of this dimension (grows with dim; clamped to the ladder top)."""
    want = 64 + int(0.5 * dim)
    for p in _MPFR_LADDER:
        if p >= want:
            return p
    return _MPFR_LADDER[-1]


def _lll_reduce(A):
    """LLL-reduce an IntegerMatrix in place. Small bases use the fast double path; larger ones (or a double
    failure) use mpfr with an EXPLICIT precision (fplll segfaults if float_type='mpfr' is given without one)."""
    if A.nrows <= HARDEN_DIM:
        try:
            LLL.reduction(A)
            return
        except Exception:
            pass
    LLL.reduction(A, method="proved", float_type="mpfr", precision=_mpfr_prec_for(A.nrows))


def _bkz_reduce(A, bkz_block, hardened):
    """BKZ-reduce. Hardened path runs PROGRESSIVE BKZ (increasing block sizes) under mpfr at an explicit
    precision with auto-abort — standard practice and numerically stable at larger dimensions."""
    if A.nrows <= 2 or not bkz_block:
        return
    target = min(bkz_block, A.nrows - 1)
    if not hardened:
        BKZ.reduction(A, BKZ.Param(block_size=target, max_loops=3))
        return
    prec = _mpfr_prec_for(A.nrows)
    blocks = [b for b in (2, 4, 8, 16, 24, 32, 45) if b < target] + [target]
    flags = BKZ.AUTO_ABORT | BKZ.GH_BND
    for b in blocks:
        BKZ.reduction(A, BKZ.Param(block_size=b, max_loops=4, flags=flags),
                      float_type="mpfr", precision=prec)


def _np_lll(B, delta=0.99):
    """Self-contained floating-point LLL (incremental Gram-Schmidt). Reduces the integer basis B in place
    and returns it. Good enough for the GSO profile; fpylll is preferred when installed."""
    B = B.astype(np.float64).copy()
    n = B.shape[0]
    Bstar = B.copy()
    mu = np.zeros((n, n))
    norm = np.zeros(n)

    def gso():
        for i in range(n):
            Bstar[i] = B[i]
            for j in range(i):
                mu[i, j] = np.dot(B[i], Bstar[j]) / norm[j] if norm[j] > 0 else 0.0
                Bstar[i] = Bstar[i] - mu[i, j] * Bstar[j]
            norm[i] = np.dot(Bstar[i], Bstar[i])

    gso()
    k = 1
    guard = 0
    while k < n and guard < 100000:
        guard += 1
        for j in range(k - 1, -1, -1):
            if abs(mu[k, j]) > 0.5:
                B[k] = B[k] - round(mu[k, j]) * B[j]
                gso()
        if norm[k] >= (delta - mu[k, k - 1] ** 2) * norm[k - 1]:
            k += 1
        else:
            B[[k, k - 1]] = B[[k - 1, k]]
            gso()
            k = max(k - 1, 1)
    return np.rint(B).astype(np.int64)


def lll_int(B):
    """Return an LLL-reduced integer basis (fpylll if available, else the numpy fallback). Used by the
    benchmark constructions so they build quickly when fpylll is installed."""
    B = np.array([[int(x) for x in row] for row in B], dtype=np.int64)
    if HAVE_FPYLLL:
        A = IntegerMatrix.from_matrix([[int(x) for x in row] for row in B])
        _lll_reduce(A)      # resilient: escalates to mpfr if the double path hits the babai instability
        return np.array([[A[i, j] for j in range(A.ncols)] for i in range(A.nrows)], dtype=np.int64)
    return _np_lll(B)


def reduce_and_profile(B, bkz_block=10, hardened=None):
    """Reduce an integer basis (rows) and return (reduced_B_int, log_gso_profile).
    log_gso_profile[i] = log ||b*_i|| after reduction.

    `hardened` selects the precision-hardened path (mpfr + progressive BKZ). Default None auto-engages it when
    the basis is larger than HARDEN_DIM; small bases (all conformance constructions) stay on the exact double
    path, so published vectors are unchanged."""
    B = np.asarray(B, dtype=object)
    B = np.array([[int(x) for x in row] for row in B], dtype=np.int64)
    if HAVE_FPYLLL:
        A = IntegerMatrix.from_matrix([[int(x) for x in row] for row in B])
        harden = (A.nrows > HARDEN_DIM) if hardened is None else hardened
        if not harden:
            LLL.reduction(A)
            if bkz_block and A.nrows > 2:
                BKZ.reduction(A, BKZ.Param(block_size=min(bkz_block, A.nrows - 1), max_loops=3))
        else:
            _lll_reduce(A)
            _bkz_reduce(A, bkz_block, hardened=True)
        M = GSO.Mat(A)
        M.update_gso()
        prof = np.array([0.5 * math.log(max(M.get_r(i, i), 1e-12)) for i in range(A.nrows)])
        red = np.array([[A[i, j] for j in range(A.ncols)] for i in range(A.nrows)], dtype=np.int64)
        return red, prof
    # numpy fallback
    red = _np_lll(B)
    # Gram-Schmidt profile of the reduced basis
    n = red.shape[0]
    Rf = red.astype(np.float64)
    bstar = Rf.copy()
    prof = np.zeros(n)
    for i in range(n):
        bstar[i] = Rf[i]
        for j in range(i):
            nj = np.dot(bstar[j], bstar[j])
            if nj > 0:
                bstar[i] = bstar[i] - (np.dot(Rf[i], bstar[j]) / nj) * bstar[j]
        prof[i] = 0.5 * math.log(max(np.dot(bstar[i], bstar[i]), 1e-12))
    return red, prof
