"""The precision-hardened reduction path (mpfr + progressive BKZ) runs and agrees with the default on a
small basis (fast). It exists to remove the fpylll 'infinite loop in babai' instability at larger dimensions."""
import pytest

from sf_smartcanary import reduce as rd
from sf_smartcanary.detector import scan, measure
from sf_smartcanary.constructions import planted_usvp


@pytest.mark.skipif(not rd.HAVE_FPYLLL, reason="needs fpylll")
def test_mpfr_precision_grows_with_dim():
    assert rd._mpfr_prec_for(64) <= rd._mpfr_prec_for(512)
    assert rd._mpfr_prec_for(2000) == rd._MPFR_LADDER[-1]


@pytest.mark.skipif(not rd.HAVE_FPYLLL, reason="needs fpylll")
def test_hardened_path_runs_and_flags_planted():
    # force the hardened path on a small planted-weak basis; must run (no babai crash) and still flag.
    B = planted_usvp(40, 8.0, 1.0, 101)
    from sf_smartcanary import scoring
    prof, eig = measure(B, bkz_block=8, hardened=True)
    assert scoring.score_from_measurements(prof, eig)["flagged"] is True


@pytest.mark.skipif(not rd.HAVE_FPYLLL, reason="needs fpylll")
def test_default_small_dim_unchanged():
    # small bases stay on the double path -> same verdict as before the hardening was added
    assert scan(planted_usvp(40, 8.0, 1.0, 101)).flagged is True
