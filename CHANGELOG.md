# Changelog

## 0.5.0 (unreleased)
- keybridge: gives the rigidity scan a REAL lattice target (resolves ATTEST §12.3) — converts a post-quantum
  key's public matrix A (ML-DSA / ML-KEM) into the integer module-LWE lattice SmartCanary scans (negacyclic
  embedding at the real modulus). Well-formed keys read rigid; malformed/backdoored/low-rank keys flag. Tested
  against real Kyber512 keys (via kyber-py + real ExpandA): all read rigid, as they should.
- Precision-hardened reduction (reduce.py): mpfr at an explicit precision + progressive BKZ, auto-engaged above
  HARDEN_DIM (128) or on a double-precision failure. Removes the fpylll "infinite loop in babai" instability that
  crashed/stalled scans at dim >= 256. Small bases (all conformance constructions) stay on the exact double path,
  so published vectors are unchanged. measure()/reduce_and_profile() take an explicit `hardened` override.
- findings/BRIDGE.md documents the resource envelope (dim 192 hardened = 164s stable vs unstable 2s on doubles;
  full dim ~1024 is an offline hours-scale job; a security-certifying scan equals breaking the scheme, ~2^118).
- NOTE: SmartCanary reads a key's lattice, not side channels; it is not a detector for the CCA-Kyber512 EM dataset.

## 0.4.0 (unreleased) - scoring contract 1.2.0
- FIX (correctness, dimension bug): the `spike` term (top Gram eigenvalue / median vs an absolute SPIKE_FLOOR)
  is NOT dimension-free -- it grows with n (Marchenko-Pastur), so secure q-ary lattices false-flagged at the
  dimensions real post-quantum keys use (8/10 at n=96, 10/10 at n>=128, all escalating/locking a governed gate).
  Dropped the spike term from the flag decision; `weakness = max(b1_out/B1_SCALE, kink/KINK_SCALE)`, both
  dimension-stable. Measured secure false-positive rate after the fix: n=96 0/10, n=128 0/8, n=160 0/5 (was
  8/10, 8/8, 4/4). Planted uSVP (n=64 and n=128) and overstretched NTRU still flag. `spike` and `r_stat` remain
  computed and reported as diagnostics.
- Contract bumped 1.1.0 -> 1.2.0; all 8 ports re-synced and conformant; conformance vectors regenerated.
- Added a regression test pinning secure-q-ary non-flagging at n=96 and n=128.
- Note (coverage): a weakness visible ONLY as a spectral spike (no b1_out/kink signature) is now a documented
  false negative; a dimension-free spectral statistic can be added if such a class is found. r_stat was evaluated
  as a replacement and rejected: it reads ~0.53 for both secure and overstretched-NTRU, so it does not separate
  the classes.

## 0.3.0 (unreleased) — 5-round sprint battle (deterministic-composer, single-model judge)
- **Scoring contract v1.1.0**: `b1_out` is now normalized by the profile's total drop (like `kink`) instead of the
  fitted slope. The slope normalization was ill-conditioned on near-flat (rigid) profiles and caused a ~32% false-
  positive rate on representative standardized module-LWE lattices. Re-calibrated `B1_SCALE` 3.0 -> 0.8 and re-synced
  all 8 ports. **Measured false-positive rate dropped 32.5% -> 5.0% (ML-KEM 0/20).**
- Expanded conformance vectors 3 -> 6 (secure x2, overstretched NTRU, small-dim edge, two planted); all 8 ports 6/6.
- PQC proof reports a **measured** module-LWE false-positive rate over N seeds, and exercises NTRU-HPS + FALCON.
- Hash canary adds sha256/sha512/shake256/blake2s and broken refs (LCG low-bits, counter) + a separation margin.
- **Independent verifier** (`tools/verify_independent.py`): a from-scratch reimplementation that must agree with the
  reference on every vector — the build does not grade itself.
- 32 tests (added real-systems FP-rate and hash-expansion coverage).

## 0.2.0 (unreleased)
- Renamed to the SmartFamily convention: distribution `sf-smartcanary`, module `sf_smartcanary`, brand SmartCanary
  (was LatticeCanary). CLIs `sf-smartcanary` / `sf-smartcanary-mcp`.
- Proof against real systems: `pqparams.py` ships the real NIST/round-3 parameter sets (ML-KEM, ML-DSA, NTRU-HPS,
  FALCON). Representative, dimension-scaled lattices at the real modulus confirm standardized module-LWE is NOT
  false-flagged, and an NTRU overstretch sweep shows weakness rising into the fatigue regime.
- Hash-structure canary: `hashcanary.py` applies the frozen spectral path (+ effective rank) to hash output; real
  SHA3-256/SHAKE-128/BLAKE2b read healthy, a broken linear hash is flagged.
- Robustness: `scoring.validate_measurements()` rejects empty/NaN/inf/degenerate inputs without changing valid
  scoring (contract frozen -> all 8 ports stay conformant).
- Expanded tests: real-systems, hash-canary, robustness suites (27 tests).

## 0.1.0 (unreleased)
- First public release: rigidity detector (profile + spectral signals), CLI (`scan`, `scoreboard`, `demo`),
  MCP server, the portable scoring spec + conformance vectors, and the Node port.
- Weakness canary for lattice crypto: flags uSVP gap, sparse secret, overstretched NTRU; passes secure q-ary.
- Cross-language ports (all conformant): Node, PHP, Ruby, Go, C, C++, Rust, Java + Python reference.
