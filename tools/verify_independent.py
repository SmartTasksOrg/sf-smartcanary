"""Independent verifier. A SECOND, from-scratch implementation of the scoring contract, written directly from
spec/rigidity-spec.json WITHOUT importing sf_smartcanary.scoring. It recomputes every conformance vector and
checks agreement with the reference's stored `expected` to 1e-6. Because this code shares no lines with the
reference (or the ports, which were translated from the reference), a latent bug present in all of them would
show up here as a disagreement. This is the "the build must not grade itself" check for the sprint battle."""
from __future__ import annotations

import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SPECDIR = os.path.join(HERE, "..", "spec")


def fit(xs, ys):
    n = len(xs)
    mx = sum(xs) / n
    my = sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    m = sxy / sxx if sxx > 0 else 0.0
    return m, my - m * mx


def med(v):
    s = sorted(v)
    k = len(s)
    return 0.0 if k == 0 else (s[k // 2] if k % 2 else 0.5 * (s[k // 2 - 1] + s[k // 2]))


def spacing(v):
    s = sorted(v)
    g = [b - a for a, b in zip(s[:-1], s[1:]) if b - a > 1e-12]
    if len(g) < 3:
        return None
    rr = [min(a, b) / max(a, b) for a, b in zip(g[:-1], g[1:])]
    return sum(rr) / len(rr)


def score(profile, eig, C):
    eps = C["eps"]
    n = len(profile)
    xs = list(range(n))
    m1, b1_ = fit(xs, profile)
    res = [p - (m1 * i + b1_) for i, p in enumerate(profile)]
    drop = max(abs(profile[0] - profile[-1]), eps)
    kink = max(abs(r) for r in res) / drop
    _, b2 = fit(xs[1:], profile[1:])
    b1o = (b2 - profile[0]) / drop                      # independent: stable normalization (>=1.1.0)
    lam = sorted(e for e in eig if e > eps)
    m = med(lam) if lam else 1.0
    spike = (lam[-1] / m) if (lam and m > 0) else float("nan")
    r = spacing([math.log(e) for e in lam]) if lam else None
    st = (spike / C["spike_floor"]) if (spike == spike and spike > C["spike_floor"]) else 0.0
    w = max(b1o / C["b1_scale"], kink / C["kink_scale"], st)
    return kink, b1o, (spike if spike == spike else None), r, w, (w >= C["flag_threshold"])


def main():
    spec = json.load(open(os.path.join(SPECDIR, "rigidity-spec.json")))
    C = spec["constants"]
    vecs = json.load(open(os.path.join(SPECDIR, "conformance-vectors.json")))
    vecs = vecs["vectors"] if isinstance(vecs, dict) else vecs
    bad = 0
    for v in vecs:
        kink, b1o, spike, r, w, fl = score(v["profile"], v["eigenvalues"], C)
        e = v["expected"]

        def close(a, b):
            if a is None or b is None:
                return a is None and b is None
            return abs(a - b) <= 1e-6
        ok = (close(kink, e["kink"]) and close(b1o, e["b1_out"]) and close(spike, e["spike"])
              and close(r, e["r_stat"]) and close(w, e["weakness"]) and fl == e["flagged"])
        print(f"  {v['name']:22} {'OK ' if ok else 'MISMATCH'}  weakness={w:.6f} flagged={fl}")
        if not ok:
            bad += 1
    print(f"\nindependent verifier: {len(vecs) - bad}/{len(vecs)} agree with reference (contract {spec['spec_version']})")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
