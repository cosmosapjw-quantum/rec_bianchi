//! C4AT independent analytic equilibrium response, not kinetic recombination.
use rec_microphysics::hydrogen_peebles::{HYREC_EI_EV, HYREC_KB_EV_K};
use rec_microphysics::saha::{Composition, SahaError, saha_equilibrium, saha_response};

#[test]
fn agrees_with_independent_sixty_digit_root_differentiation() {
    let reference = [
        (
            2500.0,
            [
                0.00034881125686903877,
                -5.397837818060774e-6,
                1.5179509855591454e-27,
            ],
        ),
        (
            4000.0,
            [
                4.701558149850248,
                -0.11481119838239248,
                2.629680498273643e-13,
            ],
        ),
        (
            7000.0,
            [0.27433199557905, -0.00649143225674563, 0.9070923588435001],
        ),
        (
            14000.0,
            [
                0.2991372138975094,
                -0.006418356026901871,
                1.0798922068537653,
            ],
        ),
        (
            22000.0,
            [
                1.0691652842009964e-6,
                -3.5397963745247554e-8,
                1.999999506873296,
            ],
        ),
        (
            50000.0,
            [
                1.5255952649349777e-14,
                -1.0803777693466368e-15,
                1.999999999999985,
            ],
        ),
    ];
    for (t, expected) in reference {
        let r = saha_response(1e9, t, 0.0818841622342).unwrap();
        assert_eq!(r.state, saha_equilibrium(1e9, t, 0.0818841622342).unwrap());
        for (v, e) in [r.dxe_dln_t, r.dxe_dln_n_h, r.dxe_df_he]
            .into_iter()
            .zip(expected)
        {
            assert!(
                (v - e).abs() <= 3e-12 * e.abs().max(1e-30),
                "T {t}: {v:e} vs {e:e}"
            );
        }
    }
}

#[test]
fn native_parameter_finite_differences_and_early_clock_chain_rule() {
    let eps = 2e-5_f64;
    let f = 0.0818841622342;
    for n in [1e6, 1e9, 1e13] {
        for t in [2500.0, 4000.0, 7000.0, 14000.0, 22000.0] {
            let r = saha_response(n, t, f).unwrap();
            let dt = (saha_equilibrium(n, t * eps.exp(), f).unwrap().xe
                - saha_equilibrium(n, t * (-eps).exp(), f).unwrap().xe)
                / (2.0 * eps);
            let dn = (saha_equilibrium(n * eps.exp(), t, f).unwrap().xe
                - saha_equilibrium(n * (-eps).exp(), t, f).unwrap().xe)
                / (2.0 * eps);
            let df = (saha_equilibrium(n, t, f + eps).unwrap().xe
                - saha_equilibrium(n, t, f - eps).unwrap().xe)
                / (2.0 * eps);
            for (a, b) in [(r.dxe_dln_t, dt), (r.dxe_dln_n_h, dn), (r.dxe_df_he, df)] {
                assert!(
                    (a - b).abs() < 3e-6 * a.abs() + 2e-10,
                    "n {n} T {t}: {a:e} {b:e}"
                );
            }
            assert!(r.dxe_dln_t >= 0.0 && r.dxe_dln_n_h <= 0.0 && r.dxe_df_he >= 0.0);
        }
    }
    let c = Composition::rec_reference();
    for z in [4000.0, 6000.0, 8000.0, 1e4] {
        let r = saha_response(
            c.n_h0_m3 * (1.0_f64 + z).powi(3),
            c.t_cmb_k * (1.0 + z),
            c.f_he,
        )
        .unwrap();
        let zp = (1.0 + z) * (-eps).exp() - 1.0;
        let zm = (1.0 + z) * eps.exp() - 1.0;
        let fd = (c.at_redshift(zp).unwrap().xe - c.at_redshift(zm).unwrap().xe) / (2.0 * eps);
        let analytic = -r.dxe_dln_t - 3.0 * r.dxe_dln_n_h;
        assert!((fd - analytic).abs() < 3e-6 * analytic.abs() + 2e-10);
    }
}

#[test]
fn pure_hydrogen_and_trace_helium_limits() {
    let n = 1e9;
    let t = 4000.0;
    let r = saha_response(n, t, 0.0).unwrap();
    let x = r.state.xe;
    let v = x * (1.0 - x) / (2.0 - x);
    assert!((r.dxe_dln_t - v * (1.5 + HYREC_EI_EV / (HYREC_KB_EV_K * t))).abs() < 2e-14);
    assert!((r.dxe_dln_n_h + v).abs() < 2e-15);
    // f=0 still has a trace-helium partial; use a temperature where helium is ionized.
    let t = 14000.0;
    let r = saha_response(n, t, 0.0).unwrap();
    let e = 1e-5;
    let x0 = saha_equilibrium(n, t, 0.0).unwrap().xe;
    let x1 = saha_equilibrium(n, t, e).unwrap().xe;
    let x2 = saha_equilibrium(n, t, 2.0 * e).unwrap().xe;
    assert!((r.dxe_df_he - (-3.0 * x0 + 4.0 * x1 - x2) / (2.0 * e)).abs() < 3e-9);
}

#[test]
fn machine_neutral_hot_limits_and_domain_preserve_original_state() {
    let cold = saha_response(1e20, 50.0, 0.08).unwrap();
    assert_eq!(cold.state.xe, 0.0); // underflow in the existing finite-precision equilibrium owner
    assert_eq!(
        (cold.dxe_dln_t, cold.dxe_dln_n_h, cold.dxe_df_he),
        (0.0, 0.0, 0.0)
    );
    for (n, t, f) in [(1e-200, 1e6, 0.08), (1e9, 1e200, 0.08), (1e9, 1e6, 0.0)] {
        let r = saha_response(n, t, f).unwrap();
        assert_eq!(r.state, saha_equilibrium(n, t, f).unwrap());
        assert!(
            [r.dxe_dln_t, r.dxe_dln_n_h, r.dxe_df_he]
                .iter()
                .all(|v| v.is_finite())
        );
        assert!((r.state.xe - (1.0 + 2.0 * f)).abs() < 1e-12);
        assert!(
            r.dxe_dln_t.abs() < 1e-12
                && r.dxe_dln_n_h.abs() < 1e-12
                && (r.dxe_df_he - 2.0).abs() < 1e-12
        );
    }
    assert_eq!(saha_response(0.0, 3000.0, 0.08), Err(SahaError::Domain));
    assert_eq!(saha_response(1e9, 3000.0, 1.0), Err(SahaError::Domain));
}
