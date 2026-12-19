"""Shared helpers for the SmartCanary / SmartGauge red-team probes."""
from __future__ import annotations

import numpy as np


def as_rows(basis):
    return np.array([[int(x) for x in row] for row in basis], dtype=object)


def random_unimodular_rebasis(basis, ops=40, seed=0):
    """Return a DIFFERENT basis of the SAME lattice: apply `ops` random unimodular row operations (add an integer
    multiple of one row to another, swap, negate). The lattice is unchanged; only the basis representation differs.
    This is the attacker's cheapest evasion attempt — hide a short vector by presenting a messy basis."""
    rng = np.random.default_rng(seed)
    B = as_rows(basis).copy()
    n = B.shape[0]
    for _ in range(ops):
        kind = rng.integers(0, 3)
        i = int(rng.integers(0, n))
        j = int(rng.integers(0, n))
        if i == j:
            continue
        if kind == 0:
            k = int(rng.integers(-3, 4))
            if k:
                B[i] = B[i] + k * B[j]          # unimodular shear
        elif kind == 1:
            B[[i, j]] = B[[j, i]]               # row swap
        else:
            B[i] = -B[i]                         # negate
    return B


def to_int2d(B):
    return np.array([[int(x) for x in row] for row in B], dtype=np.int64)
