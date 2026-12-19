# The bridge: giving the rigidity scan a real lattice target (resolves ATTEST §12.3)

ATTEST §12.3: the kit signs with Ed25519 and XMSS, neither of which has a lattice basis, so the step‑0 rigidity
scan had nothing real to read. A lattice fabricated from an Ed25519 key would measure nothing — security theatre.

## The target

The honest target is the one object whose hardness *is* a key's security: the **module‑LWE/SIS public lattice of a
post‑quantum key** (ML‑DSA / ML‑KEM). `keybridge.py` converts such a key's public matrix `A` into the integer
lattice SmartCanary scans, by negacyclic coefficient embedding at the key's real modulus `q`. `pubkey_to_basis(A,
q)` is the integration point for the kit's actual ML‑DSA key once adopted; `scan_pubkey` is the one call step 0
makes.

## What it detects, and what it cannot

- **Detects:** a malformed / tampered / backdoored key — wrong or overstretched modulus, a low‑rank or structured
  `A`, or a planted short relation. Measured (ML‑KEM‑512 params, real modulus): well‑formed → weakness 0.41 (rigid);
  planted short relation → 3.99 (FLAG); low‑rank `A` → 9.52 (FLAG).
- **Does not:** prove the scheme is secure. A correctly generated key's lattice looks rigid; if ML‑DSA itself were
  broken, this detector would still read it rigid. It is a well‑formedness / tamper / parameter‑sanity canary
  feeding the gauge — not a cryptanalysis of the standard.

## Tested against real Kyber512 keys

Using `kyber-py` (a real ML‑KEM implementation), genuine Kyber512 keypairs were generated, each key's real `A`
reconstructed via the actual ExpandA (ρ → SHAKE128), its module lattice built at q=3329, and scanned (contract
1.2.0, reducible dim‑128 slice at the real modulus):

| input | weakness | verdict |
|---|---|---|
| real Kyber512 key ×3 | 0.34 / 0.30 / 0.30 | **rigid (not flagged)** |

This is the correct result: real Kyber512 keys are mathematically well‑formed, so the canary does not flag them.
(The CCA‑Kyber512 dataset's vulnerability is an electromagnetic **side‑channel** on the implementation, which is
outside this tool's domain — it reads a key's lattice, not power/EM traces. See the note at the end.)

## Resource envelope (measured, 2‑core workstation, q=3329)

Two very different questions:

**1. A light well‑formedness scan.** LLL‑only timings on this box:

| dim | 128 | 192 | 256 | 320 |
|---|---|---|---|---|
| default double LLL | 0.6 s | 2 s | 42 s | 81 s |

The jump is not asymptotic cost — it is default‑precision fpylll becoming numerically unstable at crypto moduli
(the "infinite loop in babai", which segfaults BKZ at dim ≥ 256). The **precision‑hardened path** added to
`reduce.py` (mpfr at an explicit precision + progressive BKZ) removes the instability: dim 192 completes cleanly in
**164 s** (vs an unstable 2 s on doubles) and returns the correct verdict (secure → rigid). Stability costs ≈ 80×
here. Auto‑engages above dim 128 (`HARDEN_DIM`); below that, the fast double path and the published conformance
vectors are unchanged. For a full standardized key (dim ≈ 1024) this is an **offline, scheduled job of hours on one
core, well under ~2 GB RAM** — not interactive, and best run off the request path (ATTEST §8 already specifies
scheduled/rotation scans with per‑request reads of stored gauge state).

**2. A scan deep enough to find a short vector in a *secure* key.** That is BKZ with blocksize β ≈ 400+ in
dimension ≈ 1000 — **Kyber512's security level, ~2¹¹⁸ classical operations, thousands of core‑years.** By design.
If a feasible scan could find a short vector in a standardized key, that scan *would be* a break of Kyber512. No
resource we would realistically bring changes that.

**Conclusion for the design:** the cheap scan catches a *badly made* key in (scheduled) minutes‑to‑hours; proving a
*well‑made* key has no short vector is as hard as breaking the scheme. So the gauge's honest job here is
well‑formedness / tamper detection, and the real per‑key integrity guarantee comes from §7.2 hardware attestation
(a TEE/TPM quote over the key hash, which the 0.4.0 `AttestationPolicy` hook consumes) — not from out‑reducing
Kyber.

## Not a side‑channel tool

SmartCanary scans a key's lattice structure. It has nothing to say about power/EM traces, timing, or any
implementation side channel. Testing the CCA‑Kyber512 trace dataset's actual threat (side‑channel key recovery)
needs a trace‑analysis / ML pipeline on the EM data — a separate build. Claiming this tool "detects CCA‑Kyber512"
would be false; the correct result on those keys is rigid, which is what it returns.
