# R153-REC-EARLY-SAHA-HISTORY

Baseline REC `237721a705` (R118-C4AS C10). Theory: BASS
`research/r153_cloud_regular_massive_sky/THEORY.md`, derivation D5.

## Purpose

BASS R153 starts its histories before recombination (z_i = 1e4 to 1e5) so that the
regular Bianchi mode can be imposed in the tightly coupled plasma. The committed
HyRec history (`independent_integer_z_history.csv`) begins at z = 8000. Above it
hydrogen and helium are in ionization equilibrium, so the electron fraction is
owned by the three Saha relations; no kinetic or radiative-transfer model enters.

## What was added

* `rust/rec_microphysics/src/saha.rs`
  * `saha_equilibrium(n_H [m^-3], T [K], f_He) -> SahaState {xe, x_hii, x_heii, x_heiii}`:
    H I, He I (24.587389 eV, statistical factor 4) and He II (54.417765 eV), solved
    for the unique root of charge neutrality (bracket by halving, then Illinois
    regula falsi; the accepted root reproduces x_e to 64 ulp of 1 + 2 f_He).
  * `Composition {n_h0_m3, t_cmb_k, f_he}`, `Composition::rec_reference()`
    (n_H0 = 0.189717123521 m^-3, T_CMB = 2.7255 K,
    f_He = 0.2454/((1 - 0.2454) 3.97153) = 0.0818841622342) and `at_redshift(z)`.
  * `bass_table(z_emit, z_end, saha_dlna, history, composition)`: Saha knots uniform
    in ln(1 + z) above the highest history redshift, the history knots copied bit
    for bit below it, interpolated first and last knots. The value difference at
    the join is reported, not smoothed.
* `rust/rec_microphysics/src/bin/rec_early_history.rs`

  ```
  rec_early_history --history HISTORY.csv --z-emit Z [--z-end 0] [--saha-dlna 0.005]
                    [--n-h0-m3 X] [--t-cmb-k T] [--f-he F] > table.tsv 2> report.json
  ```

  stdout: `eta<TAB>xe_per_H` with `{:.17e}` values, eta = ln[(1 + z_emit)/(1 + z)]
  (the BASS `--ionization` format). stderr: one JSON object, schema
  `rec.r153.early_history/1`, with `z_join`, `jump_at_join`, `saha_knots`,
  `history_knots`, `xe_emit`, `xe_end`, `full_ionization_xe`, the composition, and
  the emission anchors of a BASS run: `n_h_emit_m3`, `t_emit_k` and
  `reference_h_emit_s` (Hubble rate of the REC reference cosmology,
  `rec_owned_history` constants).
* `rust/rec_microphysics/tests/r153_saha.rs` (4 tests).

## Measured (this cloud session)

| Check | Result |
|---|---|
| Saha minus committed HyRec x_e at z = 8000 | -8.62e-9 (the join jump) |
| z = 7500 / 7000 / 6500 / 6000 | -5.64e-8 / -4.82e-7 / -5.45e-6 / -4.32e-5 |
| Fully ionized limit (T -> large) | x_e = 1 + 2 f_He to 1e-13 |
| z_emit = 1e5 table | 8507 knots (506 Saha + 8001 history), x_e(emit) = 1.16376832446843248 |
| Anchors at z_emit = 1e5 | n_H = 1.89722815091967688e14 m^-3, H = 2.13070027343003640e-10 s^-1 |
| `cargo test --release --locked` | 150 passed, 0 failed (4 new) |

The Saha value falls below HyRec as He III recombination proceeds (the kinetic
history lags equilibrium), which is why the join is placed at the top of the
history rather than lower. A start inside the history range (z_emit < 8000) uses
history knots only.

## Scope

Equilibrium only. No He II/He III kinetics above z = 8000, no thermal decoupling
(T_m = T_r there to the precision of the committed history), no dependence on
anisotropy: at z > 8000 the plasma is tightly coupled and the BASS matched response
is identically zero while hydrogen is fully ionized.

The REI reionization owner uses f_He = 0.2454/(4 (1 - 0.2454)) = 0.0813013517; REI
R153 reports the difference and accepts `--f-he` so that the merged table reaches
this crate's 1 + 2 f_He.
