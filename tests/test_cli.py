import json, tempfile, os
from sf_smartcanary.cli import main

def test_cli_scan_flags_weak(capsys):
    from sf_smartcanary.constructions import planted_usvp
    import numpy as np
    B = planted_usvp(32, 8.0, 1.0, 9).tolist()
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d,"b.json"); open(p,"w").write(json.dumps(B))
        rc = main(["scan", p, "--json"])
    out = capsys.readouterr().out
    rep = json.loads(out)
    assert rc == 1 and rep["flagged"]

def test_cli_demo_runs(capsys):
    assert main(["demo"]) == 0
