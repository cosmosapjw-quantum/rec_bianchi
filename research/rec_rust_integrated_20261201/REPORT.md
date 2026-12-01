# Independent REC Rust integration, 2026-12-01 research cycle

Baseline edc8cd72d31c6a61aa488c904f9cee5ee6b2760e. Workstation local execution crossed midnight KST. Five bounded theory/coding routes (THEORY.md), not five complete ten-stage harness cycles. No native subagent tool was available; direct derivation, implementation, computation and audit. Only rec_bianchi modified; donor REI and BASS HEADs unchanged. RKTE and QF-QK sources were read, not mutated.

## Results

| Route | Implemented evidence | Interpretation |
|---|---|---|
| R1/C1 atomic | nmax 20,32,40; GL64/128/192; 30 distinct mp70 radial samples max relative 9.125e-14; Stobbe max 3.997e-15; A21=6.2649030566e8/s | Finite-shell numerical advance; no infinite-shell convergence claim. |
| R2/C2 REI material | H I/He I/He II Milne ground rates, reaction/thermal/binding event owner, stable LTE-bath free-free, two nominal RCT rates | Detailed balance and threshold diagnostics; only FF and finite-n return used in reduced live solver. RCT and ground channels not silently added to Case B. |
| R3/C3 live preparation | Two directly generated graphs at 3125,3200 K, 281/561 nodes; 4 independent reduced runs totaling 1600 steps over .05 ln a; all finite residual checks | Earlier z1600 Saha-derived gas; local Planck initial line stock. Not actual 313-channel early history. |
| R4/C4 QF and receiver | Exact positive graph memory elimination error 4.16e-17, omitted hidden initial forcing error .0611; 10016 ray-channel pairs, 20032 event blocks; gather/scatter dot error 1.46e-16; manufactured 1250-step delay reverse FD relative 3.06e-11 | Actual graph and delay labels; prescribed geometry and manufactured receiver/history tests, not original 563-state nonlinear adjoint. |
| R5/C5 RKTE/frame | LRS massless Einstein-Vlasov P4 witness, constraint max 4.75e-13 at 400 steps; final shear difference .000601592; finite-tilt Lorentz event residual 4.88e-16, 1293 threshold membership changes | Counterexample to exact low-moment closure; dimensionless geometry test and continuum event test, not coupled cosmological Bianchi solution. |

Original actual native frozen gas/history source factors replayed for all 13 prior accepted canonical steps in Rust: photon L2 max relative 9.84e-17; LU transpose dot max relative 1.85e-14. Does not replay the original nonlinear root.

n40 capture alpha/canonical 97.3656%,96.1631%; first-interval return +3.38533e-11 eV/H, FF +3.10145e-10 eV/H, compared with old missing cooling -1.81033e-5 eV/H. The two tested passive mechanisms cannot supply that required cooling. Ground-state and RCT are intentionally diagnostic. RCT assumed HeIII/H=1e-8: competing nominal coefficients differ by factor 17; emitted binding energies cannot be assumed deposited heat.

## Final reduced line runs

| Nshell | graph/group | steps | x_e | Tm K | photon stock/H |
|---|---|---:|---:|---:|---:|
|20|281 -> 140|320|.15967623225016836|3028.0212301177057|.000331732630576134|
|20|281 -> 140|640|.159676343266344|3028.0212189482045|.00033162154475057087|
|20|561|320|.15967590232635204|3028.021230211673|.00033062522752284933|
|32|281 -> 140|320|.1596040531247363|3028.0221057410063|.00033179952084792314|

The hottest transient changes from .01093 K to .02341 K on time refinement, so the transient has not converged. Endpoint delta x time=1.11e-7, frequency/group=3.30e-7 (two changes together), shell=7.22e-5. Max per-H photon number residual 5.46e-18, centered midpoint-energy residual 9.21e-14 eV/H, reduced atomic accounting residual 3.89e-16 eV/H, thermal residual 4.26e-12 eV/H. The atomic reservoir ledger is algebraic accounting, not independently transported unresolved photons. No claim of full conservation of all cosmological reservoirs.

## Validation and failures

- cargo test --offline --locked --release: 160 passed (154 prior, six new), zero failed; log TEST_FULL.log.
- Standalone copy of crate (Cargo manifests, src/data/tests/examples) rebuilt offline with empty Cargo dependency list; six research tests, actual source-factor replay and independent diagnostics passed. Final guarded 320-step rerun byte-identical to prior final scientific lane.
- verify_results.py: verifies all embedded fixture hashes, raw numerical evidence and final replay equality.
- Superseded exploratory runs retained: late Saha preparation and inconsistent grouped faces corrected; LIVE_EARLY runs precede final line-energy ownership correction. Old exploratory code was not frozen as a separate source revision. Two build errors and a failed far-wing memory discrimination preserved, not physical no-go evidence.
- Existing original accepted/reference/failed results and admission rule remain unchanged. Production owner not switched. Full helium, native early radiation closure, actual nonlinear history adjoint and general Bianchi coupling remain open.
- Source identities: DONORS.json, BINARY_BINDING.json, QUADRATURE.json. Raw results and licensed Gaunt table embedded. No external runtime; original reference regeneration still needs provenance sources. See NEXT.md and REPRODUCE.md.

- git diff --check: raw donor gauntff.dat contains one trailing space in a comment, and the raw full test transcript has a blank line at EOF. Both preserved intentionally; scoped check excluding these byte-identity evidence files passed.
