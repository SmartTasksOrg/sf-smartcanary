"""Measure SmartCanary's secure-lattice false-positive rate across dimensions (the gate-finding regression).
Run with fpylll available. Shows the spike/dimension bug is gone at contract >= 1.2.0."""
import statistics
import sys

from sf_smartcanary import detector, constructions, scoring


def main():
    if not constructions.HAVE_FPYLLL:
        print("needs the fpylll extra (pip install sf-smartcanary[fpylll]); also needs cysignals")
        return 1
    print(f"SmartCanary contract {scoring.SPEC_VERSION} — secure q-ary false-positive rate by dimension\n")
    print(f"{'n':>4} {'flagged':>9} {'med_weak':>9} {'med_spike':>10} {'med_r':>7}")
    for n in (48, 64, 96, 128, 160):
        ws, sp, rs, f = [], [], [], 0
        seeds = 10 if n < 128 else (8 if n == 128 else 5)
        for s in range(seeds):
            r = detector.scan(constructions.qary(n=n, bits=20, seed=1000 + s))
            ws.append(r.weakness); sp.append(r.spike or 0)
            rs.append(r.r_stat if r.r_stat is not None else float("nan"))
            f += 1 if r.flagged else 0
        print(f"{n:>4} {f:>4}/{seeds:<4} {statistics.median(ws):>9.2f} "
              f"{statistics.median(sp):>10.1f} {statistics.median(rs):>7.3f}")
    print("\nsecure lattices must read rigid: flagged should be 0 at every n>=64 on contract >= 1.2.0.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
