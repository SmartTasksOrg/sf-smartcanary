# SmartCanary 🐤

**A weakness canary for lattice cryptography.** Score a lattice basis for the kind of *structural* weakness that
lets a search find a short vector — the class of flaw AI-assisted cryptanalysis recently exposed in the lattice
signature scheme HAWK (a nontrivial automorphism that halved its effective key strength), and the reason national
agencies urged an immediate move to post-quantum cryptography in late 2026.

> **What it is — and is not.** SmartCanary is a *distinguisher / canary*, **not a break** of secure cryptography.
> A correctly generated ML-KEM / ML-DSA instance is rigid by design and reads as null here. **A passing score is not
> a proof of security.** Use it to catch mistakes — overstretched parameters, a structured or sparse secret, a
> biased RNG, a planted shortcut — *before* an adversary does.

Part of the **Smart\*** family. Pairs with [IAIso](https://iaiso.org) (governed, contained AI agents) and
[SmartTasks](https://smarttasks.cloud) (governed multi-agent workflows) for running crypto work under audit.

## How it works

ML-KEM-style security rests on each instance looking **maximally rigid / pseudorandom** (Decisional-LWE), so **any
detectable deviation from rigidity is a potential weakness.** SmartCanary reads that deviation off a reduced basis:

- **Profile** — a rigid lattice's log-GSO profile is a straight line (the Geometric Series Assumption). A **kink** =
  fatigue-style structure; a first vector **sticking out below the line** = a planted/short vector (a uSVP gap).
- **Spectrum** — a rigid Gram spectrum shows level repulsion, spacing ratio `r ≈ 0.53` (the Wigner value, the same
  rigidity signature as the Riemann zeta zeros). A planted structure shows up as a **spectral spike**.

These roll into one `weakness` score: near-null for rigid/secure instances, large for structured ones.

## Install

```bash
pip install sf_smartcanary                 # core (numpy only; bundled LLL fallback)
pip install "sf_smartcanary[fpylll]"       # recommended: stronger reduction + q-ary/NTRU constructions
```

## Use

```bash
sf_smartcanary demo                        # scan one weak and one secure instance
sf_smartcanary scoreboard                  # built-in benchmark set -> markdown (see SCOREBOARD.md)
sf_smartcanary scan mybasis.json           # score your own basis (JSON / CSV / whitespace); exit 1 if flagged
sf_smartcanary scan mybasis.csv --json     # machine-readable report
sf_smartcanary-mcp                         # run as an MCP tool server (stdio)
```

```python
from sf_smartcanary import scan
report = scan(basis_rows)                  # basis_rows: 2D int array (rows = basis vectors)
print(report.weakness, report.flagged, report.verdict)
```

## Cross-language — the spec is the contract

The Python package is the reference implementation. The **scoring** (profile + spectrum → score) is a portable,
numpy-free contract in [`src/sf_smartcanary/scoring.py`](src/sf_smartcanary/scoring.py), exported to
[`spec/rigidity-spec.json`](spec/rigidity-spec.json) with conformance vectors. Native ports load the same vectors
and must match the reference to `1e-6`. **Nine languages ship verified conformant: Python (reference), Node/JS, PHP,
Ruby, Go, C, C++, Rust, Java** — see [`ports/`](ports) and [`ports/CONFORMANCE.md`](ports/CONFORMANCE.md).

```bash
bash ports/conformance/run.sh             # prove every port matches the Python reference
```

Lattice reduction (LLL/BKZ) is a pluggable adapter per ecosystem; the security-relevant *decision* is identical
across languages.

## Public vs private

This repository is the **public** package. The commercial layer — running this at scale under IAIso governance and
audit as part of SmartTasks — is separate. See the strategy write-up for the open-core split.

## Scope & honesty

- Validated at research/toy dimensions; validate at cryptographic dimensions before production. Pair it with the
  [Lattice Estimator](https://github.com/malb/lattice-estimator) (theoretical parameter security); SmartCanary
  rates the *structure of an actual instance*.
- Detects lattice-structure weaknesses only — not side channels, protocols, or implementation bugs.
- Found a real weakness? Disclose responsibly (see [SECURITY.md](SECURITY.md)).

## License

Apache-2.0. See [LICENSE](LICENSE).

<!-- smarttasks-funding -->
## Supporting this work

Open-source work from **[SmartTasks.Cloud](https://smarttasks.cloud)**. We give back about 80% of
what we learn building SmartTasks - the vetted registry, [IAIso](https://github.com/SmartTasksOrg/IAISO)
and SmartFabric - as free, open tools, and we're for keeping a **human in the loop (HITL)**. Two ways
to keep it going:

- **[Fund the work](https://smarttasks.cloud/open-source)** - one-time or monthly, any amount helps
  keep these tools free. Already a monthly supporter? [Manage it here](https://smarttasks.cloud/open-source/manage).
- **[Rep the crew that keeps a human in the loop](https://smarttasks.cloud/shop)** - HITL merch
  (print-on-demand, U.S. shipping). The badge; the mission is the point.

Prefer not to spend anything? Sign up for updates on the same page - and share the work.
