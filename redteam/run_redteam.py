"""Run every SmartCanary / SmartGauge red-team probe and write results.json + a summary."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import probe_basis_invariance as p1
import probe_reduction_strength as p2
import probe_threshold_margin as p3
import probe_hash_padding as p4
import probe_signal_integrity as p5


def main():
    results = []
    for p in (p1, p2, p3, p4, p5):
        print("=" * 70)
        results.append(p.run())
    out = {"suite": "smartcanary-smartgauge-redteam", "probes": results}
    path = sys.argv[1] if len(sys.argv) > 1 else "results.json"
    json.dump(out, open(path, "w"), indent=2)
    print("=" * 70)
    print("wrote", path)
    for r in results:
        print(f"  {r['probe']:22} {r['verdict'][:80]}")


if __name__ == "__main__":
    main()
