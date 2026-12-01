# REC R118-C4AT source holdout and Saha response

## Outcome

Held-out endpoints897--1024 were captured from an unchanged1024-step native replay. Seven state/ledger/clock arrays pass dtype+shape+raw-byte identity. The conditional cross-only full-source recoil is 4.12053106491029736e-09 eV/H over 2.59821646068218536e+10 s.

Early-window goal-optimal source schedules fail to generalize in this held-out window: all tested frozen schedules are less accurate than same-budget uniform sampling. This is a finite held-out result, not a global negative theorem. The late oracle uses all late spectra and is separately identified.

| Snapshots | Uniform relative error | Frozen index goal | Frozen time goal | Late offline oracle |
|---:|---:|---:|---:|---:|
| 5 | 6.3545584686e-04 | 8.0127976634e-04 | 1.0714348439e-03 | 4.2650270417e-04 |
| 9 | 1.3634697710e-04 | 3.3646708758e-04 | 4.5713323749e-04 | 2.7986608295e-05 |
| 17 | 3.7952723246e-05 | 3.9156723075e-05 | 9.4168762602e-05 | 9.0503512244e-06 |
| 33 | 4.5465824806e-06 | 1.7249377322e-05 | 7.5074309005e-05 | 4.6577333550e-06 |

At33 snapshots, the frozen index and time policies are 3.79392x and 16.5123x worse than uniform. The late offline oracle is 1.02445x the uniform signed error: its sum of absolute local goal contributions is not the final signed-error objective, so cancellation can reverse that ranking.

## Separate error contributions

The2-knot versus3-knot dense-source recoil difference is 8.13693454343272872e-13 eV/H (1.9747295713e-04 relative). The1/2/4-substep dense-source comparison has observed order 1.00170126; the1-versus4 change is 3.93918553978609472e-14 eV/H (9.5598976873e-06 relative). These sampled discrepancies remain separate estimates; none establishes the full continuum closure or a rigorous interpolation bound.

## Independent native result

Added public saha_response(n_H,T,f_He), returning the existing equilibrium SahaState plus analytic partials with respect to lnT,lnn_H and f_He. Log-softmax ion probabilities and positive pairwise covariances give stable response near ionization saturation. Machine-neutral derivatives follow the existing root underflow branch; the mathematical finite-temperature equilibrium is not declared exactly neutral. Existing equilibrium/table outputs are unchanged.

Verification: four new native tests and four old Saha tests passed. Six temperatures with an independent60-digit root/differentiation calculation agree to relative1.666e-12. Tests cover trace helium atf_He=0, pure-H analytic cosmological derivative, native finite differences and extreme/domain behavior. Seven equilibrium response samples are in SAHA_RESPONSE.json.

## Ownership and remaining work

Physical time in the bath is the du/H integral under log-linear H between original accepted endpoints. The original captured native trajectory and this prescribed cross-only comparison are distinct numerical problems. Source return, thermal feedback and the full redshift operator remain open in PR-05C2C1B2B1E1C. The current result makes a causal/window-local source estimator with explicit source/kernel/time budget the next useful route; a frozen universal training schedule is unsupported by this test.

VigilODE supplied the signed goal-defect and separate physical-error-budget methodology; htt_base supplied physical-clock/source-owner decomposition. No full donor integrator was substituted.

Reproduction: OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 research/r118c4at_source_holdout/run.py; then science_audit.py and budget.py. Run metadata in RUN.json, raw outputs in CAPTURE/REPLAY/HOLDOUT/BUDGET.npz, strict identity correction in IDENTITY_REPAIR.json. The executed C5 capture script is available at its pinned Git commit; the current capture adds the same stronger byte check already performed on these outputs.
