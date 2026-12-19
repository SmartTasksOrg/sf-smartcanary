"""The portable scoring contract (pure-python, numpy-free)."""
from sf_smartcanary import scoring

def test_straight_profile_is_rigid():
    # a perfectly straight log-GSO profile + a smooth spectrum => low weakness, not flagged
    prof = [10 - 0.3 * i for i in range(20)]
    eig = [float(2 ** (0.1 * i) + 1) for i in range(20)]
    r = scoring.score_from_measurements(prof, eig)
    assert not r["flagged"]
    assert r["weakness"] < 1.0

def test_vector_sticking_out_flags():
    # first vector far below the line of the rest => uSVP signal => flagged
    prof = [1.0] + [10 - 0.3 * i for i in range(1, 20)]
    eig = [float(i + 1) for i in range(20)]
    r = scoring.score_from_measurements(prof, eig)
    assert r["flagged"]
    assert any("sticks out" in s for s in r["signals"])

def test_constants_exported():
    c = scoring.constants()
    assert c["flag_threshold"] == 1.0 and c["spec_version"] == scoring.SPEC_VERSION
