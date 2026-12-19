"""Run the detector over the benchmark constructions and emit a public scoreboard (markdown or JSON)."""
from __future__ import annotations

from .detector import scan
from .constructions import benchmark_set


def run_scoreboard():
    rows = []
    for name, expect, basis in benchmark_set():
        d = scan(basis).to_dict()
        d["name"] = name
        d["expect"] = expect
        rows.append(d)
    secure = [r for r in rows if r["expect"] == "secure"]
    weak = [r for r in rows if r["expect"] == "weak"]
    passed = sum(1 for r in secure if not r["flagged"])
    flagged = sum(1 for r in weak if r["flagged"])
    return {"rows": rows,
            "summary": {"secure_passed": [passed, len(secure)], "weak_flagged": [flagged, len(weak)],
                        "backend": rows[0]["backend"] if rows else "n/a"}}


def to_markdown(result):
    rs = result["rows"]
    s = result["summary"]
    out = ["# SmartCanary scoreboard", "",
           f"Backend: {s['backend']}  |  secure passed {s['secure_passed'][0]}/{s['secure_passed'][1]}  |  "
           f"weak flagged {s['weak_flagged'][0]}/{s['weak_flagged'][1]}", "",
           "| construction | expected | weakness | b1_out | spike | r | verdict |",
           "| --- | --- | --- | --- | --- | --- | --- |"]
    for r in rs:
        rstat = f"{r['r_stat']:.2f}" if r["r_stat"] is not None else "degen"
        spike = f"{r['spike']:.0f}" if r["spike"] is not None else "-"
        v = "FLAG" if r["flagged"] else "pass"
        out.append(f"| {r['name']} | {r['expect']} | {r['weakness']:.2f} | {r['b1_out']:+.1f} | "
                   f"{spike} | {rstat} | **{v}** |")
    out += ["", "A *pass* means no exploitable structure was found; it is NOT a proof of security. "
            "A *FLAG* means the instance deviates from rigidity (overstretched parameters, a structured or "
            "sparse secret, a biased RNG, or a planted shortcut) and should be investigated."]
    return "\n".join(out)
