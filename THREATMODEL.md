# SmartCanary / SmartGauge — threat model & gauge-gaming red-team

This document defends the safety claim behind the detect → gauge → govern chain: *a cryptographic/structural
weakness drives IAIso containment.* It states what an adversary can and cannot do to that chain, and backs the key
claims with a **runnable** red-team (`run_redteam.py`, results in `results.json` / `run.log`). It mirrors IAIso's
own `redteam-pressure-gaming` discipline.

Nothing here is a proof of security. The honest framing throughout: SmartCanary is a **canary for the structural
weakness signatures it models** — not a universal weakness oracle, not a cryptographic break.

## The claim under test

> If a lattice or hash carries exploitable structure, SmartCanary scores it ≥ 1 (flag), SmartGauge turns that into
> structural pressure, and IAIso escalates → releases → locks (and mandates halt on a persistent breach).

The adversary wins by breaking any link: make a weak artifact read rigid (**evasion / false negative**), keep the
weakness invisible to the deployed reducer, sit under the flag threshold, or tamper with the signal between the
detector and the engine.

## Trust boundaries & attack surface

```
 [basis/hash in] → SmartCanary.scan (reduce + score) → weakness ──┐   trust boundary ✦
                                                                   ▼
 Layer-0 RTL gauge (p_q) ─────────────────────► SmartGauge.gauge → p_struct → IAIso engine → escalate/release/lock
        ▲ attestation ✦                                   ▲ bridge trusts the number ✦
```

The ✦ marks are where integrity matters more than math: the engine acts on a **number**, and the hardware gauge is
trusted only if attestation binds it.

## Adversary model

- **A1 — crafted input:** chooses the basis/hash handed to SmartCanary (the common case: an attacker proposing
  parameters, or a malicious counterparty in a protocol).
- **A2 — environment-aware:** also knows the deployed reduction strength and the flag threshold.
- **A3 — signal-path:** can tamper with the reading in transit, supply a malicious detector/port, or drive an
  unattested Layer-0 signal.
- **A4 — availability:** wants to exhaust the reducer (DoS).

## Findings (demonstrated)

| # | Threat | Actor | Result | Status |
|---|--------|-------|--------|--------|
| T1 | Hide a weak lattice by **re-basing** it | A1 | weakness identical (9.127) across 25 random unimodular re-bases | **DEFENSE HOLDS** |
| T2 | Weakness only visible under **stronger reduction** than deployed | A2 | flagged at every block LLL..BKZ-24 for modeled classes | robust here; **residual** in theory |
| T3 | Sit in the **near-threshold band** | A2 | benign instances reach weakness 0.917 — only 0.083 under the flag | **residual (thin margin)** |
| T4 | **Pad** a broken hash with real bits to lift its rank | A1 | evades once ≥ 50% of output bits are real | **residual** |
| T5 | **Spoof** the reading / unattested L0 signal | A3 | honest reading → LOCKED+HALT; reported 0.0 → no containment at all | **residual by design** |
| T6 | Weakness with an **unmodeled signature** | A1 | — (coverage limit, argued below) | **residual (coverage)** |
| T7 | **DoS** the reducer with a huge basis | A4 | — (resource limit, argued below) | **residual (availability)** |

### T1 — re-basing cannot hide weakness (the core defense)
`probe_basis_invariance.py`. A planted-weak lattice (weakness 9.127) was re-expressed as 25 different bases of the
*same* lattice via random unimodular row operations. Every re-basing scored **exactly 9.127** and flagged. This is
structural, not luck: SmartCanary **reduces before it scores**, and reduction recovers the lattice geometry, which
is basis-independent. The cheapest, most obvious evasion — "present a messy basis" — is defeated by construction.

### T2 — reduction-strength dependence (robust here, residual in principle)
`probe_reduction_strength.py`. An NTRU instance was scored from LLL (block 1) through BKZ-24; it flagged at every
strength (weakness 6.4 → 5.8). So for the structured classes we model, the verdict does not flip with reduction
effort. The **residual**: a weakness whose short vector only emerges under reduction *stronger than the deployment
runs* would be missed. Mitigation is policy: pin a minimum reduction strength (BKZ-β) appropriate to the dimension,
and treat the reducer as part of the security contract, versioned alongside the spec.

### T3 — thin margin near the threshold
`probe_threshold_margin.py`. Sweeping benign q-ary lattices, weakness is noisy and some land at 0.87–0.92 — within
0.08 of the 1.0 flag. Two consequences: benign instances occasionally crowd the line (false-positive pressure), and
an A2 attacker aiming for ~0.95 has a plausible hide. Mitigations: **report the score, not just the boolean**, so
IAIso can apply graduated pressure below 1.0; add **hysteresis / dwell** (sustained 0.8+ is itself a signal); and
calibrate the floor per dimension rather than a global 1.0.

### T4 — hash-padding evasion
`probe_hash_padding.py`. The rank test flags gross low-rank. Mixing real SHA-3 bits into a broken linear hash lifts
effective rank above the 0.5 cut once ≥ 50% of bits are real, while half the output stays structured. So the hash
canary catches *gross* structure, not partial structure. Mitigations: combine rank with the spacing/spike signals
and an **avalanche** check, lower the rank threshold with secondary confirmation, and treat the hash canary as a
screen, not a certificate.

### T5 — signal integrity (the one that matters most)
`probe_signal_integrity.py`. The same weak system, two readings: honest (weakness 9.0) → engine LOCKED and L6 halt
mandated; a **spoofed 0.0** → zero pressure, no escalation, no halt, ever. The detector can be perfect and
containment still fails if the number is not trustworthy. This is the central deployment requirement:

- compute `p_struct` **inside the trust boundary** (in-process / in-TCB), not from an untrusted remote;
- **sign** readings end-to-end and reject unsigned ones;
- **bind the Layer-0 gauge to platform attestation** (the RTL is attestation-*bindable*; a deployment must
  actually bind it) so a forced-zero `p_q` is detectable;
- use the conformance vectors to pin that every port/the RTL computes the *same* `p_struct` — a divergent port is a
  supply-chain evasion, and the 9-language + RTL conformance suite is the defense.

### T6 — unmodeled weakness signatures (coverage limit)
SmartCanary scores three signatures: `b1_out` (uSVP gap), `kink` (fatigue bend), `spike` (spectral outlier). A
lattice weak in a way none of these captures is a false negative. This is inherent to a canary: it says "no
exploitable structure found **by these tests**," never "secure." Mitigation: keep SmartCanary as one layer behind
standardized-parameter review and independent cryptanalysis; add signatures as new attack classes are understood;
never let a pass gate a security decision on its own.

### T7 — availability
Reduction cost grows with dimension; an A4 attacker can submit an oversized basis to exhaust the reducer.
`validate_measurements` rejects degenerate/non-finite input but does not cap dimension or time. Mitigation: enforce
a dimension/time budget and run scans out-of-band from the governance hot path (a slow scan must not stall IAIso).

## What holds vs. what to deploy carefully

- **Holds by construction:** basis-invariance (T1); cross-implementation agreement (the conformance suite);
  module-LWE not false-flagged (the proof-of-work).
- **Deploy-time requirements (the residuals):** signed, in-TCB readings + L0 attestation (T5); a pinned minimum
  reduction strength (T2); score-based graduated pressure + hysteresis + per-dimension calibration (T3); multi-
  signal hash screening (T4); scoped claims and layered review (T6); resource budgets off the hot path (T7).

## Reproduce
```
export PYTHONPATH="redteam:/path/to/sf-smartcanary/src:/path/to/sf-smartgauge/src:$SITE"
python3 redteam/run_redteam.py results.json
```
