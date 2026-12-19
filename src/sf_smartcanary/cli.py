"""SmartCanary command-line interface."""
from __future__ import annotations

import argparse
import json
import sys

from ._version import __version__
from .detector import scan, FLAG_THRESHOLD
from .io import load_basis
from .scoreboard import run_scoreboard, to_markdown


def _print_report(rep, as_json):
    if as_json:
        print(json.dumps(rep.to_dict(), indent=2))
        return
    mark = "\u26a0  FLAG" if rep.flagged else "\u2713  pass"
    spike = f"{rep.spike:.0f}" if rep.spike is not None else "-"
    print(f"SmartCanary {__version__}  dim={rep.dim}  backend={rep.backend}  spec={rep.spec_version}")
    print(f"  weakness score : {rep.weakness:.3f}   (flag threshold {FLAG_THRESHOLD})")
    print(f"  b1_out={rep.b1_out:+.2f}  kink={rep.kink:.3f}  spike={spike}  r={rep.r_stat}")
    print(f"  signals        : " + "; ".join(rep.signals))
    print(f"  {mark}: {rep.verdict}")


def main(argv=None):
    p = argparse.ArgumentParser(
        prog="sf_smartcanary",
        description="A weakness canary for lattice cryptography: score a basis for exploitable structure. "
                    "Not a break of secure schemes; a passing score is not a proof of security.")
    p.add_argument("--version", action="version", version=f"sf_smartcanary {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    sc = sub.add_parser("scan", help="score a lattice basis from a file (JSON / CSV / whitespace)")
    sc.add_argument("basis", help="path to the basis file")
    sc.add_argument("--json", action="store_true", help="emit a JSON report")
    sc.add_argument("--bkz", type=int, default=10, help="BKZ block size (fpylll only)")

    sb = sub.add_parser("scoreboard", help="run the built-in benchmark set and print a scoreboard")
    sb.add_argument("--json", action="store_true", help="emit JSON instead of markdown")
    sb.add_argument("--out", help="write the scoreboard to this file")

    sub.add_parser("demo", help="scan one weak and one secure instance to show the detector working")

    a = p.parse_args(argv)

    if a.cmd == "scan":
        rep = scan(load_basis(a.basis), bkz_block=a.bkz)
        _print_report(rep, a.json)
        return 1 if rep.flagged else 0

    if a.cmd == "scoreboard":
        res = run_scoreboard()
        text = json.dumps(res, indent=2) if a.json else to_markdown(res)
        if a.out:
            open(a.out, "w").write(text + "\n")
            print(f"wrote {a.out}")
        else:
            print(text)
        return 0

    if a.cmd == "demo":
        from .constructions import planted_usvp, benchmark_set
        print("== a deliberately WEAK instance (planted uSVP gap) ==")
        _print_report(scan(planted_usvp(48, 8.0, 1.0, 7)), False)
        secure = [b for n, e, b in benchmark_set() if e == "secure"]
        if secure:
            print("\n== a SECURE instance (q-ary, ML-KEM style) ==")
            _print_report(scan(secure[0]), False)
        else:
            print("\n(install the fpylll extra for a secure q-ary instance: pip install sf_smartcanary[fpylll])")
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
