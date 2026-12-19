# SmartCanary ports — the spec is the contract

The Python package is the **reference implementation**. These are **native, dependency-free ports** of the
*scoring contract* for teams in other ecosystems who want the weakness check in their own language or CI without a
Python runtime. Nine languages, all verified conformant: **Python (ref), JavaScript/Node, PHP, Ruby, Go, C, C++,
Rust, Java.**

They do not re-invent the math. `spec/rigidity-spec.json` (the contract) and the conformance vectors are **exported
from the Python engine** (`tools/export_spec.py`) in two shapes:

- `spec/conformance-vectors.json` — canonical/human-readable (used by the Node port).
- `spec/conformance-vectors.txt` — a flat, whitespace-delimited fixture every language can read **without a JSON
  library** (used by the C/C++/Rust/Go/PHP/Ruby/Java ports).

```
src/sf_smartcanary/scoring.py  ──export──▶  spec/{rigidity-spec.json, conformance-vectors.{json,txt}}
                                                │
   ┌──────────┬──────────┬──────────┬──────────┼──────────┬──────────┬──────────┬──────────┐
 node        php        ruby        go          c         c++        rust       java
                         (each loads the same vectors and must match the reference to 1e-6)
```

A port is **conformant** when, for every vector, it returns the same `weakness`, `flagged`, and signal values as
the Python reference (floats to `1e-6`; `flagged` exact). Prove it:

```
$ bash ports/conformance/run.sh
== node ==
  usvp_gap             OK  (weakness 192.273864, FLAG)
  ...
ALL AVAILABLE PORTS CONFORMANT
```

The runner builds and runs whichever toolchains are installed and skips the rest.

## What the ports cover (and what they do not)

The **scoring** is the portable contract: given a reduced basis's log-GSO **profile** and its Gram **eigenvalues**,
compute the rigidity score and verdict. That is pure arithmetic and ports exactly (see `src/sf_smartcanary/scoring.py`
— standard-library only, no numpy).

**Lattice reduction** (LLL / BKZ) is a separate, pluggable step. The Python reference uses fpylll (or a numpy
fallback). A port in another language supplies the profile and eigenvalues from its own ecosystem's lattice library
(NTL / FLINT in C/C++, a native LLL, or by shelling out to the reference) and then applies this scoring. This keeps
the security-relevant decision identical across languages while letting each ecosystem choose its reducer.

See `CONFORMANCE.md` for the port status table, tolerances, and honest limitations.

## Adding a port

Translate `src/sf_smartcanary/scoring.py`, read `spec/conformance-vectors.txt` (or `.json`), compare to the
`expected` fields to `1e-6`, exit non-zero on any mismatch, and add a line to `ports/conformance/run.sh`.
