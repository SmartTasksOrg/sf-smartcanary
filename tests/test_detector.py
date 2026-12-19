from sf_smartcanary import scan
from sf_smartcanary.constructions import planted_usvp, benchmark_set

def test_weak_usvp_flags():
    r = scan(planted_usvp(40, gap=8.0, density=1.0, seed=3))
    assert r.flagged and r.weakness > 1.0

def test_sparse_flags():
    assert scan(planted_usvp(40, gap=4.0, density=0.12, seed=4)).flagged

def test_report_shape():
    d = scan(planted_usvp(32, gap=6.0, density=1.0, seed=5)).to_dict()
    for k in ("dim","weakness","flagged","verdict","b1_out","kink","spike","r_stat","signals","backend","spec_version"):
        assert k in d

def test_secure_passes_if_fpylll():
    for name, expect, basis in benchmark_set():
        if expect == "secure":
            assert not scan(basis).flagged, f"{name} should pass"
