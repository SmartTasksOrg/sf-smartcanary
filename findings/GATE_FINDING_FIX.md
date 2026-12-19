# Fix: the spike term read dimension, not weakness (scoring contract 1.2.0)

**The finding is confirmed.** A reported failure ("the step 0–1 lattice shortcut rejects legitimate keys") showed
that SmartCanary false-flags *secure* q-ary lattices at the dimensions real post-quantum keys use. The gate demo
never tested that case — run without `fpylll`, `qary()`/`ntru()` raise, so only the numpy-only planted
constructions were reachable and the secure case literally could not be built. Reproduced independently here.

## Reproduced — secure q-ary lattices only, before the fix (contract 1.1.0)

| n | flagged | median weakness | median spike | score driver |
|---|---|---|---|---|
| 48 | 1/10 | 0.71 | 20 | kink |
| 64 | 0/10 | 0.52 | 39 | kink |
| 96 | 8/10 | 1.07 | 161 | **spike** |
| 128 | 8/8 | 4.11 | 617 | **spike** |
| 160 | 4/4 | 16.15 | 2423 | **spike** |

(`tools/dimension_sweep.py`.) The spike column tracks the flag rate: once `spike` crosses the absolute
`SPIKE_FLOOR = 150` around n≈96 it alone sets the score.

## Cause — the statistic is not dimension-free

`spike` is the top Gram eigenvalue over the median. For *any* random lattice that ratio grows with dimension
(Marchenko–Pastur / Wigner). Compared against a fixed floor, the term inevitably dominates as n grows, so above
n≈96 the detector reads **dimension, not weakness**. No fixed floor fixes this; the statistic itself is the
problem.

## Fix — drop spike from the flag decision

`weakness = max(b1_out / B1_SCALE, kink / KINK_SCALE)` — the two signals that are dimension-stable. `spike` and
`r_stat` are still computed and reported as diagnostics, just not used to flag.

Why this is sufficient (measured across secure / planted / overstretched NTRU, all dimensions): `b1_out` catches
planted uSVP (≈1.5 at every n) and `kink` catches *both* planted (≈9) and overstretched NTRU (≈4–5) at every n,
while both stay well under 1 for secure lattices (kink for secure actually *decreases* with n). Everything spike
caught, b1_out or kink already catch — so spike added no detection, only false positives.

**Why not `r_stat` (the finding's suggested replacement)?** Measured, `r_stat` reads ~0.52 for secure lattices
**and** ~0.53–0.59 for overstretched NTRU — it does not separate the classes, so promoting it to a flag signal
would lose detection. It stays a reported diagnostic. The finding's diagnosis of the *cause* was exactly right;
the better remedy is removing the broken term, not swapping in r_stat.

## After the fix (contract 1.2.0)

| n | secure flagged (was) |
|---|---|
| 96 | **0/10** (8/10) |
| 128 | **0/8** (8/8) |
| 160 | **0/5** (4/4) |

Detection intact: planted uSVP flags at n=64 (9.48) and n=128 (9.75); overstretched NTRU flags (≈4.8). Pinned by
`tests/test_real_systems.py::test_secure_qary_not_dimension_flagged`. All 8 language ports re-synced to 1.2.0 and
conformant; vectors regenerated.

## Honest residuals
- **Coverage:** a weakness visible *only* as a spectral spike (no b1_out/kink signature) is now a documented
  false negative. If such a class is found, add a **dimension-free** spectral statistic (e.g. the spike measured
  against the Marchenko–Pastur edge for the instance's aspect ratio), not an absolute floor.
- **Small dimension:** one secure seed at n=48 still flags (kink noise at tiny n), unrelated to the dimensional
  bug and far below where real keys live.
- **Packaging:** the `[fpylll]` extra should also declare `cysignals`, or the secure constructions remain
  unbuildable and this case stays untested — which is why it was missed.

## What it means for the gate / attestation spec
Steps 1–5 of the attestation design stand on their own. Step 0–1 (a lattice screen) can now anchor on this
detector **at real key dimensions** without rejecting legitimate keys — but only with contract ≥ 1.2.0. The
earlier `b1_out` drop-normalisation patch (1.1.0) does **not** fix this: it helps small-n `b1_out` noise and does
nothing where spike dominated.
