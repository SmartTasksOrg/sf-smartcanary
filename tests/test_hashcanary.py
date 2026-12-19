"""The hash-structure canary must pass real cryptographic hashes and flag a linear/affine fake."""
import pytest

from sf_smartcanary import hashcanary as hc


@pytest.mark.parametrize("name,fn", list(hc.REAL_HASHES.items()))
def test_real_hashes_healthy(name, fn):
    rep = hc.scan_hash(fn, rows=96, cols=96, seed=1, name=name)
    assert not rep["flagged"], f"{name} wrongly flagged: {rep}"


def test_weak_affine_flagged():
    rep = hc.scan_hash(hc.weak_affine_bits, rows=96, cols=96, seed=1, name="weak_affine")
    assert rep["flagged"], f"weak affine hash not flagged: {rep}"


def test_determinism():
    a = hc.scan_hash(hc.sha3_256_bits, seed=3)
    b = hc.scan_hash(hc.sha3_256_bits, seed=3)
    assert a == b
