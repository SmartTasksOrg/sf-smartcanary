"""The SmartCanary detector: reduce a basis, measure its profile + spectrum, then apply the portable scoring
contract (scoring.py). A weakness canary / distinguisher, NOT a break of secure cryptography; a passing score is
not a proof of security."""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
import numpy as np

from .reduce import reduce_and_profile, HAVE_FPYLLL
from . import scoring

FLAG_THRESHOLD = scoring.FLAG_THRESHOLD


@dataclass
class Report:
    dim: int
    weakness: float
    flagged: bool
    verdict: str
    b1_out: float
    kink: float
    spike: float | None
    r_stat: float | None
    signals: list
    backend: str
    spec_version: str = scoring.SPEC_VERSION

    def to_dict(self):
        return asdict(self)


def _active_region(profile):
    """q-ary-aware normalization. A q-ary lattice (ML-KEM/ML-DSA style) has a benign 'Z-shape' reduced profile:
    a flat plateau of q-vectors (log q), then the GSA slope, then a flat zero plateau. Those plateaus are NOT a
    planted-secret gap, but the kink/b1_out signals misread the bend as structure. We trim the near-flat head and
    tail so the signals see only the sloped (informative) region. This is a NO-OP on a clean GSA profile (e.g.
    planted uSVP has no plateaus), so weak detection is unchanged; it only removes the q-ary false-positive."""
    n = len(profile)
    if n < 8:
        return profile
    gaps = [profile[i + 1] - profile[i] for i in range(n - 1)]
    ag = [abs(g) for g in gaps]
    mx = max(ag)
    if mx <= scoring.EPS:
        return profile
    thr = 0.20 * mx  # a "flat" step is < 20% of the steepest step (the GSA slope)
    lo = 0
    while lo < n - 1 and abs(gaps[lo]) < thr:
        lo += 1
    hi = n - 1
    while hi > 0 and abs(gaps[hi - 1]) < thr:
        hi -= 1
    if hi - lo + 1 < max(4, n // 4):     # refuse to over-trim: keep at least a quarter / 4 points
        return profile
    return profile[lo:hi + 1]


def measure(basis, bkz_block=10, qary_aware=True, hardened=None):
    """Reduce the basis and return (profile, eigenvalues) -- the inputs to the portable scoring contract.
    qary_aware trims benign q-ary plateaus from the profile (see _active_region). `hardened` selects the
    precision-hardened reduction (mpfr + progressive BKZ); None auto-engages it above reduce.HARDEN_DIM."""
    B = np.array([[int(x) for x in row] for row in basis], dtype=np.int64)
    red, prof = reduce_and_profile(B, bkz_block=bkz_block, hardened=hardened)
    prof = [float(p) for p in prof]
    if qary_aware:
        prof = _active_region(prof)
    G = red.astype(np.float64) @ red.astype(np.float64).T
    lam = np.linalg.eigvalsh(G)          # ascending
    lam = [float(e) for e in lam if e > scoring.EPS]
    return prof, lam


def scan(basis, bkz_block=10) -> Report:
    """Score an integer lattice basis (rows) for exploitable structure."""
    profile, eigenvalues = measure(basis, bkz_block=bkz_block)
    scoring.validate_measurements(profile, eigenvalues)
    r = scoring.score_from_measurements(profile, eigenvalues)
    backend = "fpylll" if HAVE_FPYLLL else "numpy-LLL (install the [fpylll] extra for stronger reduction)"
    return Report(dim=r["dim"], weakness=r["weakness"], flagged=r["flagged"], verdict=r["verdict"],
                  b1_out=r["b1_out"], kink=r["kink"], spike=r["spike"], r_stat=r["r_stat"],
                  signals=r["signals"], backend=backend, spec_version=r["spec_version"])
