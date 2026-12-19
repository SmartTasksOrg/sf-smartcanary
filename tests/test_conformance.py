"""The Python reference reproduces every exported conformance vector exactly."""
import json, os, pytest
from sf_smartcanary import scoring

VEC = os.path.join(os.path.dirname(__file__), "..", "spec", "conformance-vectors.json")

@pytest.mark.skipif(not os.path.exists(VEC), reason="run tools/export_spec.py first")
def test_reference_matches_vectors():
    data = json.load(open(VEC))
    for v in data["vectors"]:
        got = scoring.score_from_measurements(v["profile"], v["eigenvalues"])
        for k in ("kink","b1_out","spike","r_stat","weakness"):
            a, b = got[k], v["expected"][k]
            assert (a is None and b is None) or abs(a-b) <= 1e-6, f"{v['name']}.{k}: {a} != {b}"
        assert got["flagged"] == v["expected"]["flagged"]
