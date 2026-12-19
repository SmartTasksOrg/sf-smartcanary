"""Proof against real systems: SmartCanary must not false-flag standardized module-LWE parameter sets, and must
flag NTRU in the overstretched regime. Skips the fpylll-only parts when the extra is not installed."""
import pytest

from sf_smartcanary.detector import scan

pqp = pytest.importorskip("sf_smartcanary.pqparams")


@pytest.mark.skipif(not pqp.HAVE_FPYLLL, reason="needs fpylll extra")
@pytest.mark.parametrize("name", ["ML-KEM-512", "ML-KEM-768", "ML-KEM-1024", "ML-DSA-44", "ML-DSA-65", "ML-DSA-87"])
def test_standardized_kem_not_flagged(name):
    """A representative lattice at the standard's real modulus q has no planted gap -> must read rigid/null."""
    B, meta = pqp.kem_lattice(name, reduced_dim=64, seed=7)
    rep = scan(B)
    assert meta["real_params"]["q"] in (3329, 8380417)
    assert not rep.flagged, f"{name} false-flagged: weakness={rep.weakness} signals={rep.signals}"


@pytest.mark.skipif(not pqp.HAVE_FPYLLL, reason="needs fpylll extra")
def test_module_lwe_false_positive_rate_low():
    """Measured false-positive rate on standardized module-LWE (dim-scaled) must stay under the 10% screening
    threshold. This is the stable-b1_out fix in v1.1.0 (was ~32% with slope-normalized b1_out)."""
    total = flags = 0
    for name in ["ML-KEM-512", "ML-DSA-44"]:  # two distinct moduli
        for s in range(20):
            B, _ = pqp.kem_lattice(name, reduced_dim=64, seed=2000 + s)
            total += 1
            flags += 1 if scan(B).flagged else 0
    assert flags / total <= 0.10, f"FP rate too high: {flags}/{total}"


@pytest.mark.skipif(not pqp.HAVE_FPYLLL, reason="needs fpylll extra")
def test_overstretch_ntru_always_flags():
    """Every NTRU instance across the q sweep flags as structured. (Contract 1.2.0 dropped the dimension-
    dependent spike term; detection is now kink-driven, so the earlier 'monotone rising with q' artifact no
    longer holds — but the meaningful invariant does: NTRU is a structured family and must flag at every q.)"""
    sweep = pqp.overstretch_sweep(n=32, qs=[2048, 4096, 2 ** 14, 2 ** 16], seed=2)
    for q, B, meta in sweep:
        assert scan(B).weakness >= 1.0, f"NTRU q={q} not flagged"


@pytest.mark.skipif(not pqp.HAVE_FPYLLL, reason="needs fpylll extra")
@pytest.mark.parametrize("n", [96, 128])
def test_secure_qary_not_dimension_flagged(n):
    """Regression for the spike/dimension bug (contract 1.2.0): secure q-ary lattices at real key dimensions
    must NOT flag. Before the fix, the absolute SPIKE_FLOOR made these flag 8-10/10 at n>=96."""
    from sf_smartcanary.constructions import qary
    flags = sum(1 for s in range(6) if scan(qary(n=n, bits=20, seed=1000 + s)).flagged)
    assert flags == 0, f"secure q-ary n={n} false-flagged {flags}/6 (spike/dimension regression)"
