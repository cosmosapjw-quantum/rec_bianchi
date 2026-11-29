# R118-C4AH REC: thermal exchange and actual causal-history transpose

**Original node PR-05C2C1B2B1E1C remains PARTIAL_ADVANCE_NOT_ADMITTED.** The cycle adds explicit thermal-source accounting, finite mesh/time comparisons and a retarded-history transpose. Original acceptance is unchanged.

## Actual trajectory results

Positive energy below is photon collision energy gain; gas recoil exchange is its negative. The kinetic model explicitly prescribes E_kin=(3/2) k_B T_mid Delta x. This is a conditional mean-energy particle-exchange model, not the microscopic effective multilevel kinetic provider.

| Owner | n | Thermal mode | Steps | Photon gain (eV/H) | Final x_HII | Final T (K) |
|---|---:|---|---:|---:|---:|---:|
| cut | 2 | kinetic_recoil | 1773 | 2.123764187405e-06 | 0.13893670586090 | 2991.82652166082 |
| cut | 4 | kinetic_recoil | 1773 | 2.159427168178e-06 | 0.13893796474097 | 2991.82652162659 |
| cut | 2 | kinetic_zero | 1773 | 2.123764199646e-06 | 0.13893670591854 | 2991.82653242862 |
| cut | 4 | fixed | 1773 | 2.159427190657e-06 | 0.13893796452695 | 2991.82648490369 |
| retain | 4 | fixed | 1773 | 2.097479641267e-06 | 0.13897009355787 | 2991.82648490369 |
| cut | 4 | kinetic_recoil | 512 | 1.757646739530e-07 | 0.15857011122402 | 3026.82876717388 |

n=2 and4 have71and141continuum nodes. Five runs cover all1773 donor intervals; the512-step run subdivides only the first256 intervals. All six scheduled executions completed; SUITE.json stores actual commands/status/return codes.

## Decisions and remaining physics

- The compensated zero-owned-kinetic trial entered unsupported temperature territory. Five admissible fixed-temperature HII roots give negative thermal residuals in the tested range. At the tight spectral bound3028.00076875K, the required extra kinetic removal is−8.668956996e−6eV/H in the first interval. This is local finite evidence, not a global root-exclusion theorem. See FIRSTLAW_BOUNDARY.json and PARTICLE_ENERGY.md.
- The retain−cut photon-energy difference flips sign between n2 andn4, while the x_HII gap grows. Physical interface ownership is unresolved; OWNERSHIP.json separates two centre and two exterior native edges exactly.
- Under the named kinetic model, n2→n4 changes photon gain+1.67923449% and final x+1.25888007e−6. The recoil-on/off temperature change−1.07678038e−5K exceeds the n2/n4 temperature difference−3.42306521e−8K. This comparison is observable-specific.
- kinetic_zero deliberately omits gas-side recoil and leaves a combined exchange mismatch equal to photon gain. It is a control, not a closed total-energy trajectory.
- Half steps on the256-cell prefix change photon gain+0.0432610%; full-clock temporal convergence and n8 remain open.

## Separate research result

HISTORY_ADJOINT.json audits the actual fixed-geometry Map.mom3 event rule on55targets spanning the1773-cell clock,3rays,9incoming channels and all7source coefficient orders, including the nonmonotonic Lyman source mapping. The sparse map is7425×335097 with81710nonzeros. Forward comparison against unchanged mom3 gives2.41095e−16relative error; reverse dot-product defect is1.85703e−17gross. It is a history suboperator transpose; nonlinear gas, moving geometry and active limiter derivatives are separate obligations.

## Validation and reproduction

Fixed128-cell regression reproduces all8common archived arrays exactly. SCIENCE_AUDIT.json recomputes photon/thermal balances in extended precision; full modeled recoil runs have per-step gas-energy defects below1e−15eV/H and cumulative defects about7.2e−14eV/H. INPUT_MANIFEST.json binds80files to observed bytes and pinned prior Git sources. build_thermal.py reproduces production code byte-for-byte; thermal.py restores the pinned VigilODE ABI automatically from committed compressed bytes.

From this repository, run with OPENBLAS_NUM_THREADS=1 and OMP_NUM_THREADS=1:

```bash
python3 research/r118c4ah_thermal_history/build_thermal.py
python3 research/r118c4ah_thermal_history/run_suite.py
python3 research/r118c4ah_thermal_history/history_transpose.py
python3 research/r118c4ah_thermal_history/science_audit.py
python3 research/r118c4ah_thermal_history/analyze.py
```

BASS source inputs are the exact recorded sibling checkout files, not synthesized replacements. The current selected cycle ends after C10; NEXT.md records the next original-node work without executing it.

## Publication and cleanup

C10 includes PRESERVED_COEFFICIENTS.npz and the exact checkpoint payload-preservation map. Root verifies its pushed Git blob before subsequent cleanup; final external receipts record actual deletion and all60project stages. DOC_CORRECTION.json and STORAGE_CORRECTION.json preserve the source-count and ignored-archive corrections. The original node remains partial.
