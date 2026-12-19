"""Proof-against-real-systems harness. Runs SmartCanary against real standardized PQC parameters and real hash
functions, printing a results table. Output is captured into the proof-of-work package. Honest by construction:
module-LWE constructions are dimension-scaled at the standard's real modulus (never claims full-dimension BKZ)."""
from __future__ import annotations

import json
import sys

from sf_smartcanary import pqparams as pqp
from sf_smartcanary import hashcanary as hc
from sf_smartcanary.detector import scan


def main():
    import sys as _sys
    seeds = 20
    for a in _sys.argv[1:]:
        if a.startswith("--seeds="):
            seeds = int(a.split("=")[1])
    out = {"module_lwe": [], "module_lwe_fp_rate": None, "ntru_structured": [], "ntru_overstretch": [],
           "hashes": [], "backend": None, "seeds": seeds}

    print(f"== Standardized module-LWE (ML-KEM / ML-DSA) — false-positive rate over {seeds} seeds (must be ~0) ==")
    if pqp.HAVE_FPYLLL:
        total = flags = 0
        for name in ["ML-KEM-512", "ML-KEM-768", "ML-KEM-1024", "ML-DSA-44", "ML-DSA-65", "ML-DSA-87"]:
            ws, fl = [], 0
            for s in range(seeds):
                B, meta = pqp.kem_lattice(name, reduced_dim=64, seed=1000 + s)
                r = scan(B)
                out["backend"] = r.backend
                ws.append(r.weakness)
                fl += 1 if r.flagged else 0
            total += seeds
            flags += fl
            mean_w = sum(ws) / len(ws)
            out["module_lwe"].append({"set": name, "q": meta["q"], "mean_weakness": round(mean_w, 4),
                                      "max_weakness": round(max(ws), 4), "false_flags": fl, "seeds": seeds})
            print(f"  {name:12} q={meta['q']:>8}  mean_weakness={mean_w:6.4f}  max={max(ws):6.4f}  "
                  f"false_flags={fl}/{seeds}")
        out["module_lwe_fp_rate"] = flags / total if total else None
        print(f"  --> measured false-positive rate: {flags}/{total} = {out['module_lwe_fp_rate']:.4f}")
    else:
        print("  (skipped: fpylll extra not installed)")

    print("\n== NTRU-family at standardized q (NTRU-HPS, FALCON) — reads structured (ring lattice) ==")
    if pqp.HAVE_FPYLLL:
        for label, q in [("NTRU-HPS-2048", 2048), ("NTRU-HPS-4096", 4096), ("FALCON q=12289", 12289)]:
            B, meta = pqp.ntru_lattice(n=32, q=q, seed=5)
            r = scan(B)
            out["ntru_structured"].append({"label": label, "q": q, "weakness": r.weakness, "flagged": r.flagged})
            print(f"  {label:16} q={q:>6}  weakness={r.weakness:8.3f}  {'FLAG' if r.flagged else 'pass'}")

    print("\n== NTRU overstretch sweep (fixed n=32) — weakness must rise and cross 1.0 ==")
    if pqp.HAVE_FPYLLL:
        for q, B, meta in pqp.overstretch_sweep(n=32, qs=[257, 2048, 4096, 2 ** 13, 2 ** 14, 2 ** 16], seed=2):
            r = scan(B)
            row = {"q": q, "weakness": r.weakness, "flagged": r.flagged}
            out["ntru_overstretch"].append(row)
            print(f"  q={q:>6}  weakness={r.weakness:8.3f}  {'FLAG' if r.flagged else 'pass'}")
    else:
        print("  (skipped: fpylll extra not installed)")

    print("\n== Hash-structure canary — real hashes healthy, broken references flagged ==")
    allh = [(n, f, False) for n, f in hc.REAL_HASHES.items()] + [(n, f, True) for n, f in hc.BROKEN_HASHES.items()]
    for name, fn, is_broken in allh:
        r = hc.scan_hash(fn, rows=96, cols=96, seed=1, name=name)
        tag = name + ("(broken)" if is_broken else "")
        out["hashes"].append({"name": tag, "eff_rank": r["eff_rank"], "cols": r["cols"],
                              "rank_ratio": r["rank_ratio"], "spike": r["spike"], "flagged": r["flagged"]})
        print(f"  {tag:22} eff_rank={r['eff_rank']:>3}/{r['cols']}  rank_ratio={r['rank_ratio']:.3f}  "
              f"{'FLAG' if r['flagged'] else 'healthy'}")
    sep = hc.separation_margin()
    out["hash_separation"] = sep
    print(f"  --> separation margin (min real - max broken rank_ratio): "
          f"{sep['real_min_rank_ratio']:.3f} - {sep['broken_max_rank_ratio']:.3f} = {sep['margin']:.3f}")

    # sanity gates
    ok = True
    if out["module_lwe"]:
        ok &= (out["module_lwe_fp_rate"] <= 0.10)         # documented screening threshold on scaled module-LWE
    if out["ntru_overstretch"]:
        ok &= out["ntru_overstretch"][-1]["flagged"]       # overstretched NTRU flags
    ok &= all((row["flagged"] == ("weak" in row["name"] or "broken" in row["name"])) for row in out["hashes"])
    print("\nGATES:", "PASS" if ok else "FAIL")
    outpath = next((a for a in sys.argv[1:] if not a.startswith("--")), None)
    if outpath:
        json.dump(out, open(outpath, "w"), indent=2)
        print("wrote", outpath)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
