"""Hash-structure canary: the same spectral rigidity test, applied to hash functions.

The lattice canary asks "does the Gram spectrum of this reduced basis look like structured (exploitable) or like
a rigid random matrix?". The identical question is meaningful for a hash function's output: bits from a good
cryptographic hash behave like independent fair coins, so a matrix of hash outputs is a random (Wishart) matrix
whose spectrum follows Marchenko-Pastur with Wigner-like level spacing and NO outlier spike. A broken or linear
"hash" produces a low-rank / highly structured matrix: a big spectral spike and collapsed level spacing.

So we reuse the FROZEN spectral path from scoring.py (the spike ratio and the nearest-neighbour spacing ratio) --
no new calibration, one source of truth -- and apply it to hashes. This does NOT claim to cryptanalyze SHA-3; it
is a health/structure canary that distinguishes a sane cryptographic hash from a structurally broken one.

Usage:
    from sf_smartcanary.hashcanary import scan_hash, sha3_256_bits, weak_affine_bits
    scan_hash(sha3_256_bits)     # -> healthy, not flagged
    scan_hash(weak_affine_bits)  # -> flagged (linear structure)
"""
from __future__ import annotations

import hashlib
import math

import numpy as np

from .scoring import EPS, SPIKE_FLOOR, _median, _spacing_ratio

# Expected mean spacing ratio of a rigid (random-matrix) spectrum; a healthy hash should be near Wigner, a
# collapsed/structured spectrum falls toward Poisson or has too few distinct levels to score.
WIGNER_R = 0.53
POISSON_R = 0.39
HASH_SPIKE_FLAG = SPIKE_FLOOR  # reuse the frozen spike floor as the structure threshold


# ---- bit sources: real cryptographic hashes (hashlib) and a deliberately weak reference ----
def _bits_from_bytes(b: bytes, want: int):
    out = []
    for byte in b:
        for k in range(8):
            out.append(1 if (byte >> k) & 1 else 0)
            if len(out) == want:
                return out
    return out


def sha3_256_bits(msg: bytes, want: int):
    acc, ctr = b"", 0
    while len(acc) * 8 < want:
        acc += hashlib.sha3_256(msg + ctr.to_bytes(4, "big")).digest()
        ctr += 1
    return _bits_from_bytes(acc, want)


def shake_128_bits(msg: bytes, want: int):
    return _bits_from_bytes(hashlib.shake_128(msg).digest((want + 7) // 8), want)


def blake2b_bits(msg: bytes, want: int):
    acc, ctr = b"", 0
    while len(acc) * 8 < want:
        acc += hashlib.blake2b(msg + ctr.to_bytes(4, "big")).digest()
        ctr += 1
    return _bits_from_bytes(acc, want)


def _digest_bits(algo):
    def f(msg: bytes, want: int):
        acc, ctr = b"", 0
        while len(acc) * 8 < want:
            acc += hashlib.new(algo, msg + ctr.to_bytes(4, "big")).digest()
            ctr += 1
        return _bits_from_bytes(acc, want)
    return f


sha256_bits = _digest_bits("sha256")
sha512_bits = _digest_bits("sha512")
blake2s_bits = _digest_bits("blake2s")


def shake_256_bits(msg: bytes, want: int):
    return _bits_from_bytes(hashlib.shake_256(msg).digest((want + 7) // 8), want)


def weak_affine_bits(msg: bytes, want: int, period: int = 8):
    """A broken 'hash': the output is LINEAR and rank-deficient. A tiny set of `period` base bits is derived from
    the message, and every output bit is a fixed affine (XOR) combination of those base bits, repeating with a
    short period. The output therefore lives in a space of very low rank -> one dominant spectral spike. This is
    exactly the structure a real hash must not have; the canary must flag it."""
    inb = _bits_from_bytes(msg, max(64, period * 4))
    base = []
    for r in range(period):
        acc = (r & 1)
        for t in range(3):
            acc ^= inb[(3 * r + 7 * t + 1) % len(inb)]
        base.append(acc)
    out = []
    for j in range(want):
        # affine combination of the low-rank base, periodic in j -> rank <= period
        out.append(base[j % period] ^ base[(2 * j + 1) % period])
    return out


def weak_lcg_bits(msg: bytes, want: int):
    """A broken 'hash' built from the LOW bits of a poor LCG (RANDU-style). Low LCG bits have very short periods,
    so columns repeat -> rank-deficient. The canary must flag it."""
    seed = int.from_bytes((msg + b"\x00" * 8)[:8], "big") | 1
    x = seed % (2 ** 31)
    out = []
    for _ in range(want):
        x = (65539 * x) % (2 ** 31)   # RANDU
        out.append(x & 1)             # lowest bit: period-2 structure
    return out


def weak_counter_bits(msg: bytes, want: int):
    """A broken 'hash' that is just a counter: most output bits are constant across messages -> many constant
    columns -> rank-deficient. Must be flagged."""
    base = int.from_bytes((msg + b"\x00" * 8)[:8], "big")
    out = []
    for j in range(want):
        out.append((base >> (j % 6)) & 1)  # only 6 varying bit positions, rest periodic
    return out


def _hash_matrix(bitfunc, rows: int = 96, cols: int = 96, seed: int = 0):
    """Build a rows x cols matrix in {-1,+1} from a hash's output bits, one row per message."""
    M = np.empty((rows, cols), dtype=np.float64)
    for i in range(rows):
        msg = (seed * 1_000_003 + i).to_bytes(8, "big")
        bits = bitfunc(msg, cols)
        M[i] = np.array([1.0 if b else -1.0 for b in bits], dtype=np.float64)
    return M


def scan_hash(bitfunc, rows: int = 96, cols: int = 96, seed: int = 0, name: str = "hash"):
    """Apply the frozen spectral rigidity test to a hash function. Returns a report dict."""
    M = _hash_matrix(bitfunc, rows, cols, seed)
    # Gram matrix (cols x cols); eigenvalues ascending.
    G = M.T @ M
    eig = np.linalg.eigvalsh(G)
    top = float(max(eig)) if len(eig) else 0.0
    # effective (numerical) rank: eigenvalues above a relative tolerance of the largest.
    rel_tol = 1e-6 * top if top > 0 else EPS
    sig = sorted(float(e) for e in eig if e > rel_tol)
    eff_rank = len(sig)
    rank_ratio = eff_rank / cols if cols else 0.0
    med = _median(sig) if sig else 1.0
    spike = (sig[-1] / med) if (sig and med > 0) else float("nan")
    r_stat = _spacing_ratio([math.log(e) for e in sig]) if len(sig) >= 4 else None

    # A healthy random hash matrix is (near) full rank with a Marchenko-Pastur bulk; a linear/periodic/broken
    # hash is rank-deficient. Rank deficiency is the primary, most robust broken-structure signal.
    rank_deficient = rank_ratio < 0.5
    structured_spike = (spike == spike and spike > HASH_SPIKE_FLAG)
    poissonish = (r_stat is not None and r_stat < 0.5 * (WIGNER_R + POISSON_R))
    flagged = bool(rank_deficient or structured_spike or
                   (spike == spike and spike > 0.25 * HASH_SPIKE_FLAG and poissonish))

    signals = []
    if rank_deficient:
        signals.append("rank-deficient spectrum (eff.rank %d/%d): linear/periodic structure" % (eff_rank, cols))
    if structured_spike:
        signals.append("spectral spike (%.0fx bulk): low-rank structure" % spike)
    if poissonish:
        signals.append("collapsed level spacing (r=%.3f): non-random structure" % r_stat)
    if not signals:
        signals.append("none: spectrum random-matrix-like (healthy)")

    return {
        "name": name,
        "rows": rows, "cols": cols,
        "eff_rank": eff_rank,
        "rank_ratio": round(rank_ratio, 6),
        "spike": (round(spike, 6) if spike == spike else None),
        "r_stat": (round(r_stat, 6) if r_stat is not None else None),
        "flagged": flagged,
        "signals": signals,
        "verdict": ("WEAK: non-random structure in hash output" if flagged
                    else "healthy: hash output is random-matrix-like (not a proof of security)"),
    }


REAL_HASHES = {"sha3_256": sha3_256_bits, "shake_128": shake_128_bits, "shake_256": shake_256_bits,
               "blake2b": blake2b_bits, "blake2s": blake2s_bits, "sha256": sha256_bits, "sha512": sha512_bits}

BROKEN_HASHES = {"weak_affine": weak_affine_bits, "weak_lcg": weak_lcg_bits, "weak_counter": weak_counter_bits}


def separation_margin(rows: int = 96, cols: int = 96, seed: int = 1):
    """Measure the gap between the weakest real hash and the strongest broken reference, by rank_ratio.
    A positive margin means the canary cleanly separates healthy from broken."""
    real = {n: scan_hash(f, rows, cols, seed, n)["rank_ratio"] for n, f in REAL_HASHES.items()}
    broken = {n: scan_hash(f, rows, cols, seed, n)["rank_ratio"] for n, f in BROKEN_HASHES.items()}
    return {"real_min_rank_ratio": min(real.values()), "broken_max_rank_ratio": max(broken.values()),
            "margin": min(real.values()) - max(broken.values()), "real": real, "broken": broken}
