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

<!-- smarttasks-finder -->
## ðŸ§­ Which problem are you solving? â€” SmartTasks / IAIso system finder

SmartTasks / IAIso is a family of open-source **AI governance and safety** tools: they sit between your AI agents, LLMs
and the systems they touch, and enforce limits, consent, audit and human approval. If you arrived here from any of the
situations below, this table points you at the system that addresses it. Everything is Apache-2.0 and installable from
source; the Python pieces publish to PyPI.

**Are you dealing with any of these?**

| If you're seeing / worried aboutâ€¦ (AI Â· IT Â· infrastructure Â· security Â· OT) | The system that addresses it |
|---|---|
| **Runaway AI agents**, agents that ignore safety prompts, infinite tool-call loops, unbounded autonomous behaviour, agentic AI with no brakes | [IAIso framework](https://github.com/SmartTasksOrg/IAISO) Â· [iaiso-governor](https://github.com/SmartTasksOrg/iaiso-governor) |
| **Multi-agent / swarm** coordination risk, agents amplifying each other, cascading automation | [iaiso-governor](https://github.com/SmartTasksOrg/iaiso-governor) Â· [sf-smartmoat](https://github.com/SmartTasksOrg/sf-smartmoat) |
| **Surprise LLM bills**, token-spend runaway, no per-agent cost cap, OpenAI/Anthropic/Bedrock cost control, FinOps for AI | [sf-smartllmcost](https://github.com/SmartTasksOrg/sf-smartllmcost) |
| **Prompt injection, jailbreaks**, tool-call abuse, untrusted content steering an agent | [sf-smartprompt](https://github.com/SmartTasksOrg/sf-smartprompt) Â· [sf-smartmoat](https://github.com/SmartTasksOrg/sf-smartmoat) |
| **Secrets / PII leaking** into prompts, logs or uploads; data exfiltration by an agent; secret scanning | [sf-smartpangolin](https://github.com/SmartTasksOrg/sf-smartpangolin) |
| Needing a **human in the loop** â€” approvals for risky or irreversible actions, routed to Slack / Teams / email | [IAIso approvals + HITL](https://github.com/SmartTasksOrg/IAISO) |
| **Consent / identity / scope** for machine actions â€” OIDC, single-use tokens bound to an exact action | [sf-consentsync](https://github.com/SmartTasksOrg/sf-consentsync) |
| **OT / SCADA / ICS / industrial** exposure â€” agents touching PLCs, Modbus, OPC-UA, DNP3, IEC 61850, BACnet, EtherNet/IP, CNC machine tools | [iaiso-integrations](https://github.com/SmartTasksOrg/iaiso-integrations) Â· [sf-smarthardwareguard](https://github.com/SmartTasksOrg/sf-smarthardwareguard) |
| **Network / infrastructure** device governance, automation reaching switches, routers, firewalls | [sf-smartnetguard](https://github.com/SmartTasksOrg/sf-smartnetguard) |
| **Automotive / vehicle / robotics** control safety (CAN, UDS, ROS 2 motion commands) | [sf-smartvehicleguard](https://github.com/SmartTasksOrg/sf-smartvehicleguard) Â· [iaiso-integrations](https://github.com/SmartTasksOrg/iaiso-integrations) |
| **GPU / compute / energy** runaway â€” GPU power and thermal limits, per-process energy, Kubernetes / cgroup resource caps, datacenter & edge compute | [iaiso-integrations](https://github.com/SmartTasksOrg/iaiso-integrations) Â· [iaiso-layer0-governor](https://github.com/SmartTasksOrg/iaiso-layer0-governor) |
| **Compliance & audit** â€” EU AI Act, NIST AI RMF, ISO 42001, ISO 27001, SOC 2, GDPR, HIPAA, OWASP LLM/Agentic Top-10, MITRE ATLAS; a tamper-evident audit trail | [sf-smartstandard](https://github.com/SmartTasksOrg/sf-smartstandard) Â· [sf-smartpolicytranslator](https://github.com/SmartTasksOrg/sf-smartpolicytranslator) |
| **MCP / agent-framework** governance â€” LangGraph, CrewAI, AutoGen, OpenAI Agents SDK, Claude Agent SDK, Model Context Protocol | [iaiso-integrations](https://github.com/SmartTasksOrg/iaiso-integrations) Â· [sf-smartgate](https://github.com/SmartTasksOrg/sf-smartgate) |
| **Reliability** â€” agent failover, canary rollout, circuit-breaking, safe routing and switchover | [sf-smartfallback](https://github.com/SmartTasksOrg/sf-smartfallback) Â· [sf-smartcanary](https://github.com/SmartTasksOrg/sf-smartcanary) Â· [sf-smartroute](https://github.com/SmartTasksOrg/sf-smartroute) Â· [sf-smartswitch](https://github.com/SmartTasksOrg/sf-smartswitch) |

**The common thread:** most AI safety "hopes" the model behaves. These tools make safety *mechanical* â€” measured limits,
consent bound to the exact action, fail-closed behaviour when signals go missing, and an audit trail â€” so an agent is
contained whether or not it cooperates. New here? Start with the [IAIso framework](https://github.com/SmartTasksOrg/IAISO)
for the model, then pick the system above that matches your angle. Full list: [SmartTasksOrg on GitHub](https://github.com/SmartTasksOrg).
<!-- /smarttasks-finder -->

<!-- smarttasks-stackmap -->
## ðŸ§± Where this fits in the stack

Position of **sf-smartcanary** in the SmartTasks / IAIso dependency graph, derived from the repos' own manifests. Full map: [dependency & link matrix](https://github.com/SmartTasksOrg/IAISO/blob/main/IAIso/DEPENDENCY_MATRIX.md).

**Supporting repos it depends on (upstream):** none declared â€” this repo stands alone at the base of its chain.

**Dependent repos that build on it (downstream):** none declared yet.

```mermaid
flowchart TD
  sf_smartcanary([sf-smartcanary]):::self
  fam([SmartTasks / IAIso family]) -.composes with.- sf_smartcanary
  classDef self fill:#0b6,stroke:#073,color:#fff;
```
<!-- /smarttasks-stackmap -->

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
