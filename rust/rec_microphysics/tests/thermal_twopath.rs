use rec_microphysics::rec_integrated::{
    autonomous::{compare_absorption, compare_capture},
    material::verner,
};
#[test]
fn isotropic_opacity_exact_for_every_represented_initial_mode() {
    let z = compare_absorption(0., 20., 1e22, 0.5, 8, 64).unwrap();
    let survival = (-1e22 * verner(0, 20.).unwrap()).exp();
    for (j, (&full, &hier)) in z.directional.iter().zip(&z.hierarchy).enumerate() {
        let initial = match j {
            0 => 1.,
            4 => 0.5 / 3.,
            _ => 0.,
        };
        assert!((full - initial * survival).abs() < 2e-13);
        assert!((hier - initial * survival).abs() < 2e-13);
    }
}
#[test]
fn directional_threshold_reflects_and_transparent_cell_matches_initial() {
    let lo = compare_absorption(-0.02, 13.7, 1e22, 0.5, 8, 64).unwrap();
    let hi = compare_absorption(0.02, 13.7, 1e22, 0.5, 8, 64).unwrap();
    for (a, b) in [
        (lo.directional, hi.directional),
        (lo.hierarchy, hi.hierarchy),
    ] {
        for (j, (x, y)) in a.iter().zip(&b).enumerate() {
            assert!((x - (-1_f64).powi(j as i32) * y).abs() < 1e-13);
        }
    }
    let v = compare_absorption(0.3, 1., 1e22, 0.5, 4, 48).unwrap();
    assert!((v.hierarchy[0] - 1.).abs() < 5e-15 && (v.hierarchy[4] - 1. / 6.).abs() < 5e-15);
}
#[test]
fn invalid_inputs_and_nonpositive_occupation_refused() {
    for (b, e, col, amp, l, n) in [
        (1., 20., 1., 0., 4, 20),
        (0., f64::NAN, 1., 0., 4, 20),
        (0., 20., -1., 0., 4, 20),
        (0., 20., 1., 2., 4, 20),
        (0., 20., 1., 0., 12, 8),
    ] {
        assert!(compare_absorption(b, e, col, amp, l, n).is_err());
    }
    assert!(compare_capture(8, 63, 3000., &[1.]).is_err());
}
#[test]
fn common_tangent_has_proper_normalization_and_collision_sign() {
    let e = 20.;
    let col = 1e22;
    let de = 1e-4;
    let s = verner(0, e).unwrap();
    let ds = (verner(0, e + de).unwrap() - verner(0, e - de).unwrap()) / (2. * de);
    let expected = (-col * s).exp() * col * (s + e * ds) / 3_f64.sqrt();
    let b = 1e-4;
    let plus = compare_absorption(b, e, col, 0., 4, 48).unwrap();
    let minus = compare_absorption(-b, e, col, 0., 4, 48).unwrap();
    for (p, m) in [
        (plus.hierarchy, minus.hierarchy),
        (plus.directional, minus.directional),
    ] {
        assert!(((p[1] - m[1]) / (2. * b) - expected).abs() < 2e-8);
    }
}
#[test]
fn finite_column_times_zero_opacity_is_transparent_at_extreme_finite_column() {
    let c = compare_absorption(0.5, 1., f64::MAX, 0., 4, 32).unwrap();
    assert!((c.directional[0] - 1.).abs() < 1e-13);
    assert!((c.hierarchy[0] - 1.).abs() < 1e-13);
}
#[test]
fn exactly_at_threshold_tiny_nonzero_tilt_splits_the_sky() {
    let e = 13.6;
    let tau = 1e22 * verner(0, e).unwrap();
    let rep = (-tau).exp();
    for b in [-1e-20, 1e-20] {
        let c = compare_absorption(b, e, 1e22, 0., 4, 48).unwrap();
        assert!((c.directional[0] - (1. + rep) / 2.).abs() < 1e-13);
    }
    let c = compare_absorption(0., e, 1e22, 0., 4, 48).unwrap();
    assert!((c.directional[0] - rep).abs() < 1e-13);
}
