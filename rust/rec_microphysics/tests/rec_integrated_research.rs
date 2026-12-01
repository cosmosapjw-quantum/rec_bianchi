use rec_microphysics::rec_integrated::{atom, causal, geometry, line, material};

#[test]
fn finite_shell_lte_and_return_sign() {
    let a = atom::Atom::new(8).unwrap();
    let t = 3028.0305;
    let eq = a.rates(t, t, 128).unwrap();
    let cold = a.rates(t * 0.99999, t, 128).unwrap();
    let hot = a.rates(t * 1.00001, t, 128).unwrap();
    assert_eq!(eq.ret, 0.);
    assert!(cold.ret > 0. && hot.ret < 0.);
    assert!(eq.partition < 1e-11 && eq.db < 1e-12);
    for e in [0.001, 0.1, 1., 10.] {
        assert!((atom::sigma(1, 0, e).unwrap() / atom::stobbe(e) - 1.).abs() < 1e-10);
    }
}
#[test]
fn material_equilibrium_and_thresholds() {
    let t = 3028.0305;
    for a in 0..3 {
        let z = material::ground(a, t, t, 128).unwrap();
        assert!((z.alpha_eq / (z.saha * z.beta) - 1.).abs() < 1e-12);
        assert!((z.k_eq / (z.saha * z.beta_e) - 1.).abs() < 1e-12);
    }
    assert_eq!(material::verner(0, 13.).unwrap(), 0.);
    assert!(material::verner(0, 14.).unwrap() > 0.);
    assert_eq!(material::free_free(t, t, 0., 256).unwrap().0, 0.);
    assert!(material::free_free(t * 0.99999, t, 0., 256).unwrap().0 > 0.);
    assert!(material::free_free(t * 1.00001, t, 0., 256).unwrap().0 < 0.);
}
#[test]
fn native_source_factor_replay() {
    let rows = line::replay().unwrap();
    assert_eq!(rows.len(), 13);
    assert!(
        rows.iter()
            .all(|r| r[0] < 1e-12 && r[1] < 1e-10 && r[4].abs() < 1e-12)
    );
}
#[test]
fn causal_receiver_and_hidden_initial_state() {
    let r = causal::receiver_audit().unwrap();
    assert!(r[0] < 1e-10 && r[1] < 1e-10 && r[4] == 10016.);
    let a = causal::delay_audit();
    assert!((a[1] - a[2]).abs() < 1e-10 && a[4] < 1e-7);
    let m = causal::memory_audit().unwrap();
    assert!(m[0] < 1e-12 && m[1] > 1e-8 && m[2] < 1e-12);
    assert_eq!(causal::bernstein([1., 0.5, 1. / 3.]).unwrap(), [1.; 3]);
    assert!(causal::bernstein([1., 0., 1.]).is_err());
}
#[test]
fn finite_shear_and_material_frame() {
    let a = geometry::witness(200, 64);
    assert!(a[4] < 1e-9 && a[5].abs() > 1e-5);
    let b = geometry::tilt().unwrap();
    assert!(b[0] < 1e-12 && b[1] < 1e-12 && b[2] < 1e-12 && b[5] > 0.);
}
#[test]
fn reduced_line_live_ledgers() {
    let a = line::RateGrid::new(8).unwrap();
    let g = line::Graph::new(8, 70).unwrap();
    let (_, rows) = line::prepare(&g, &a, 0.04, 128).unwrap();
    assert_eq!(rows.len(), 128);
    for z in rows {
        assert!(z.state.y.iter().all(|x| x.is_finite() && *x >= 0.));
        assert!(z.number_res.abs() < 1e-13 && z.energy_res.abs() < 1e-10);
        assert!(z.atomic_ledger.abs() < 1e-10 && z.thermal.energy_residual.abs() < 1e-10);
    }
}
