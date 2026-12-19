import json, tempfile, os
from sf_smartcanary.io import load_basis

def test_json_and_csv_roundtrip():
    B = [[1,0,0],[2,5,0],[3,1,7]]
    with tempfile.TemporaryDirectory() as d:
        jp = os.path.join(d,"b.json"); open(jp,"w").write(json.dumps(B))
        cp = os.path.join(d,"b.csv"); open(cp,"w").write("\n".join(",".join(map(str,r)) for r in B))
        import numpy as np
        assert np.array_equal(load_basis(jp), np.array(B))
        assert np.array_equal(load_basis(cp), np.array(B))
