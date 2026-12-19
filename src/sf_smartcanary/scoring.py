"""The portable rigidity-scoring contract.

This module is deliberately pure Python (standard library only, no numpy): it defines the EXACT arithmetic that
turns a reduced basis's measurements into a weakness score and verdict. It is the spec that every language port
must match (see ../../spec/rigidity-spec.json and ../../ports/). Lattice reduction is a separate, pluggable step
(see reduce.py); this scoring is what is conformance-tested across languages.

Inputs:
  profile      : list of log||b*_i|| (the log-GSO profile of a REDUCED basis), length n.
  eigenvalues  : list of positive eigenvalues of the reduced basis's Gram matrix, length n.

Outputs (a dict): kink, b1_out, spike, r_stat, weakness, flagged, signals, verdict.
"""
from __future__ import annotations

import math

# --- calibration constants (the contract; exported into spec/rigidity-spec.json) ---
SPEC_VERSION = "1.2.0"
KINK_SCALE = 0.12
B1_SCALE = 0.8
SPIKE_FLOOR = 150.0
FLAG_THRESHOLD = 1.0
EPS = 1e-9


def _linfit(xs, ys):
    """Least-squares slope, intercept for ys ~ slope*xs + intercept."""
    n = len(xs)
    mx = sum(xs) / n
    my = sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    slope = sxy / sxx if sxx > 0 else 0.0
    intercept = my - slope * mx
    return slope, intercept


def _median(vals):
    s = sorted(vals)
    n = len(s)
    if n == 0:
        return 0.0
    return s[n // 2] if n % 2 else 0.5 * (s[n // 2 - 1] + s[n // 2])


def _spacing_ratio(vals):
    """Mean nearest-neighbour spacing ratio <r> (~0.53 Wigner/rigid, ~0.39 Poisson). None if too few gaps."""
    s = sorted(vals)
    gaps = [b - a for a, b in zip(s[:-1], s[1:]) if (b - a) > 1e-12]
    if len(gaps) < 3:
        return None
    ratios = [min(a, b) / max(a, b) for a, b in zip(gaps[:-1], gaps[1:])]
    return sum(ratios) / len(ratios)


def validate_measurements(profile, eigenvalues):
    """Robustness guard (does NOT alter the scoring contract). Raise ValueError on inputs that would make the
    score meaningless or non-deterministic: empty profile, non-finite values, or non-positive eigenvalues.
    Valid inputs pass through untouched, so conformance vectors are unaffected."""
    if profile is None or len(profile) == 0:
        raise ValueError("profile is empty")
    if any((p != p) or (p in (float("inf"), float("-inf"))) for p in profile):
        raise ValueError("profile contains non-finite values (NaN/inf)")
    if eigenvalues is None:
        raise ValueError("eigenvalues is None")
    if any((e != e) or (e in (float("inf"), float("-inf"))) for e in eigenvalues):
        raise ValueError("eigenvalues contain non-finite values (NaN/inf)")
    if eigenvalues and max(eigenvalues) <= 0:
        raise ValueError("eigenvalues are all non-positive (degenerate / zero basis)")
    return True


def score_from_measurements(profile, eigenvalues):
    """The contract. Given the log-GSO profile and the Gram eigenvalues of a reduced basis, return the report."""
    n = len(profile)
    xs = list(range(n))

    slope, intercept = _linfit(xs, profile)
    resid = [p - (slope * i + intercept) for i, p in zip(xs, profile)]
    drop = max(abs(profile[0] - profile[-1]), EPS)
    kink = max(abs(r) for r in resid) / drop

    # b1_out: how far the first GSO norm sits below the line fit through the rest, normalized by the profile's
    # TOTAL DROP (stable) rather than by the fitted slope (ill-conditioned on near-flat/rigid profiles). This is
    # what keeps a rigid q-ary (ML-KEM/ML-DSA) lattice from being false-flagged. [contract >= 1.1.0]
    slope2, intercept2 = _linfit(xs[1:], profile[1:])
    b1_out = (intercept2 - profile[0]) / drop

    lam = [e for e in eigenvalues if e > EPS]
    med = _median(lam) if lam else 1.0
    spike = (lam[-1] / med) if (lam and med > 0) else float("nan")  # lam assumed ascending
    r_stat = _spacing_ratio([math.log(e) for e in lam]) if lam else None

    # weakness is the worst of the two DIMENSION-STABLE signals. The raw spike ratio (top Gram eigenvalue / median)
    # is NOT dimension-free -- it grows with n for any random lattice (Marchenko-Pastur), so an absolute SPIKE_FLOOR
    # made secure q-ary lattices false-flag at the dimensions real keys use (all of them by n~128). b1_out and kink
    # already catch planted uSVP and overstretched NTRU at every dimension, so spike is dropped from the flag
    # decision and kept only as a reported diagnostic. [contract >= 1.2.0]
    weakness = max(b1_out / B1_SCALE, kink / KINK_SCALE)
    flagged = weakness >= FLAG_THRESHOLD

    signals = []
    if b1_out / B1_SCALE >= 1.0:
        signals.append("short vector sticks out of the profile (uSVP gap / planted secret)")
    if kink / KINK_SCALE >= 1.0:
        signals.append("profile kink (fatigue-style structure)")
    if not signals:
        signals.append("none: profile straight (spike is a dimension-dependent diagnostic, not a flag)")

    verdict = ("WEAK: exploitable structure detected" if flagged
               else "rigid/null: no exploitable structure found (not a proof of security)")

    return {
        "spec_version": SPEC_VERSION,
        "dim": n,
        "kink": round(kink, 9),
        "b1_out": round(b1_out, 9),
        "spike": (round(spike, 9) if spike == spike else None),
        "r_stat": (round(r_stat, 9) if r_stat is not None else None),
        "weakness": round(weakness, 9),
        "flagged": bool(flagged),
        "signals": signals,
        "verdict": verdict,
    }


def constants():
    return {"spec_version": SPEC_VERSION, "kink_scale": KINK_SCALE, "b1_scale": B1_SCALE,
            "spike_floor": SPIKE_FLOOR, "flag_threshold": FLAG_THRESHOLD, "eps": EPS}
