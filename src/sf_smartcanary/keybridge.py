"""keybridge — give the rigidity scan a real lattice target (resolves ATTEST.md §12.3).

The problem §12.3 names: the kit signs with Ed25519 and XMSS, neither of which has a lattice basis, so the step-0
rigidity scan had nothing real to read. A lattice fabricated from an Ed25519 key would measure nothing — security
theatre. The honest target is the one object whose hardness actually is a key's security: the **module-LWE/SIS
public lattice of a post-quantum key** (ML-DSA / ML-KEM). This module turns such a key's public matrix A into the
integer lattice SmartCanary scans, by negacyclic coefficient embedding at the key's real modulus q.

What a scan of that lattice does and does NOT tell you (state this to anyone deploying it):
  - DOES catch a MALFORMED or TAMPERED key: wrong/overstretched modulus, a low-rank or structured A, or a
    planted short relation (a backdoor trapdoor) — the key was not generated honestly. Well-formed standardized
    keys read rigid (contract >= 1.2.0, which removed the dimension-dependent spike false positives).
  - Does NOT prove the standard is secure. If ML-DSA itself were broken, a correctly generated key's lattice
    still looks rigid to this detector. This is a well-formedness / tamper / parameter-sanity canary feeding the
    gauge, not a cryptanalysis of the scheme.

Dimension: full standardized lattices ((k+l)*256) are a datacenter BKZ job. In a CPU deployment the scan runs a
dimension-scaled representative at the REAL modulus and real module shape (reduced ring degree n_red), honestly
labelled scaled=True — the same discipline as pqparams. `pubkey_to_basis` is the integration point for the kit's
actual ML-DSA key once adopted; `scan_pubkey` is the one call step 0 makes.
"""
from __future__ import annotations

import numpy as np

from .detector import scan
from .reduce import lll_int, HAVE_FPYLLL

# Standardized module-lattice schemes: full ring degree, modulus, module dims (k rows, l cols).
RING_PARAMS = {
    "ML-DSA-44":   {"n": 256, "q": 8380417, "k": 4, "l": 4, "eta": 2},
    "ML-DSA-65":   {"n": 256, "q": 8380417, "k": 6, "l": 5, "eta": 4},
    "ML-DSA-87":   {"n": 256, "q": 8380417, "k": 8, "l": 7, "eta": 2},
    "ML-KEM-512":  {"n": 256, "q": 3329,    "k": 2, "l": 2, "eta": 3},
    "ML-KEM-768":  {"n": 256, "q": 3329,    "k": 3, "l": 3, "eta": 2},
    "ML-KEM-1024": {"n": 256, "q": 3329,    "k": 4, "l": 4, "eta": 2},
}


def negacyclic(coeffs, q):
    """Integer matrix of multiplication by the polynomial `coeffs` in Z_q[x]/(x^n + 1) (negacyclic).
    Column j is x^j * a reduced mod x^n+1, with the wrap-around coefficients negated."""
    n = len(coeffs)
    M = np.zeros((n, n), dtype=np.int64)
    c = np.asarray(coeffs, dtype=np.int64) % q
    for j in range(n):
        for i in range(n):
            k = i - j
            M[i, j] = c[k] % q if k >= 0 else (-c[k + n]) % q
    return M


def _poly_matrix_to_int(A, q):
    """A is a k x l array of length-n coefficient vectors; return the (k*n) x (l*n) integer block matrix."""
    k = len(A); ll = len(A[0]); n = len(A[0][0])
    out = np.zeros((k * n, ll * n), dtype=np.int64)
    for i in range(k):
        for j in range(ll):
            out[i * n:(i + 1) * n, j * n:(j + 1) * n] = negacyclic(A[i][j], q)
    return out


def pubkey_to_basis(A, q, reduce=True):
    """Build the primal q-ary module lattice basis from a public matrix A (list[k][l] of length-n coeff vectors).

    Basis of the LWE lattice  [[ I_{ln} , A_int^T ], [ 0 , q I_{kn} ]]  over the integers: a well-formed
    pseudorandom A gives a rigid (straight-profile) reduced basis; an A carrying an unusually short relation
    gives a vector out of line. This is the object step 0 scans."""
    A_int = _poly_matrix_to_int(A, q)          # (k*n) x (l*n)
    kn, ln = A_int.shape
    top = np.hstack([np.eye(ln, dtype=np.int64), A_int.T % q])      # ln x (ln+kn)
    bot = np.hstack([np.zeros((kn, ln), dtype=np.int64), q * np.eye(kn, dtype=np.int64)])
    B = np.vstack([top, bot])
    return lll_int(B) if (reduce and HAVE_FPYLLL) else B


def _cbd(rng, n, eta):
    """Centered binomial (the real ML-KEM/ML-DSA secret/error distribution), length n."""
    a = rng.integers(0, 2, size=(n, eta)).sum(1)
    b = rng.integers(0, 2, size=(n, eta)).sum(1)
    return (a - b).astype(np.int64)


def generate_pubkey(name, n_red=32, seed=0, tamper=None):
    """Generate a REAL module-LWE public key at a standardized scheme's modulus and module shape, at a reducible
    ring degree n_red (scaled; labelled). Returns (A, meta). `tamper` injects a specific defect for the negative
    case: 'overstretch' (fatigue modulus), 'planted' (short relation / backdoor), 'lowrank' (structured A)."""
    if name not in RING_PARAMS:
        raise KeyError(name)
    p = RING_PARAMS[name]
    q = p["q"] if tamper != "overstretch" else 2 ** 23      # overstretched modulus (fatigue regime)
    k, l, eta = p["k"], p["l"], p["eta"]
    rng = np.random.default_rng(seed)
    A = [[(rng.integers(0, q, size=n_red).astype(np.int64)) for _ in range(l)] for _ in range(k)]
    if tamper == "lowrank":
        for i in range(1, k):                                # rows become copies -> structured / low rank
            A[i] = [arr.copy() for arr in A[0]]
    if tamper == "planted":
        # plant an unusually short secret so the LWE lattice has a short vector out of line (a trapdoor/backdoor)
        for i in range(k):
            for j in range(l):
                A[i][j][1:] = 0
                A[i][j][0] = 1                               # A ~ identity-like: tiny secret satisfies it
    meta = {"name": name, "q": q, "k": k, "l": l, "n_red": n_red, "scaled": True,
            "tamper": tamper, "note": "representative module-LWE lattice at the scheme's real modulus"}
    return A, meta


def scan_pubkey(A, q, bkz_block=10):
    """The one call step 0 makes: build the key's module lattice and scan it. Returns the SmartCanary Report."""
    if not HAVE_FPYLLL:
        raise RuntimeError("keybridge scan needs the fpylll extra (pip install sf-smartcanary[fpylll]); "
                           "it also needs cysignals")
    B = pubkey_to_basis(A, q, reduce=True)
    return scan(B, bkz_block=bkz_block)
