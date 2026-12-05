use rec_microphysics::optical_readout::{Error, History};
fn unit() -> History {
    History::new(vec![(0., 1.), (1., 1.)]).unwrap()
}
#[test]
fn bounded_methods_and_alias() {
    let h = unit();
    let mut y = [0.; 4];
    h.constant_batch(&[0., 1., 2., 3.], &mut y).unwrap();
    assert_eq!(y, [0., 1., 2., 3.]);
    let curve = |t: f64| (8. * (t - 1.)).exp();
    let v = h.adaptive(curve, 1e-11, 2000).unwrap();
    assert!((v.tau - (-(-8f64).exp_m1() / 8.)).abs() < 1e-11 && v.subdivisions > 0);
    assert_eq!(h.adaptive(curve, 1e-13, 5), Err(Error::Budget));
    assert_eq!(h.adaptive(|_| -1., 1e-7, 100), Err(Error::Measure));
    let alias = |t: f64| ((0..5).map(|i| t - i as f64 / 4.).product::<f64>()).powi(2);
    assert_eq!(h.adaptive(alias, 1e-12, 1000).unwrap().tau, 0.);
    let resolved = History::new(vec![(0., 1.), (0.125, 1.), (1., 1.)]).unwrap();
    assert!((resolved.adaptive(alias, 1e-14, 20000).unwrap().tau - 5. / 1419264.).abs() < 1e-14);
}
#[test]
fn invalid_input_and_roundoff() {
    for p in [
        vec![],
        vec![(0., 1.), (0., 2.)],
        vec![(1., 0.), (0., 1.)],
        vec![(f64::NAN, 0.), (1., 1.)],
    ] {
        assert!(matches!(History::new(p), Err(Error::Grid)));
    }
    let h = unit();
    let mut out = [0.];
    assert_eq!(h.constant_batch(&[-1.], &mut out), Err(Error::Measure));
    let tiny = History::new(vec![(1., 1.), (1f64.next_up(), 1.)]).unwrap();
    assert_eq!(tiny.adaptive(|_| 1., 1e-5, 100), Err(Error::Resolution));
}
#[test]
fn per_ray_results_and_failures_are_identical() {
    let h = History::new(
        (0..257)
            .map(|i| (i as f64 / 256., 1. + i as f64 / 512.))
            .collect(),
    )
    .unwrap();
    let w = |ray: usize, s: f64| {
        if ray == 10 {
            -1.
        } else {
            (1. + s * (ray as f64 + 1.) / 100.).recip()
        }
    };
    let (a, wa) = h.ray_batch(32, w, 1e-10, 3000, 1).unwrap();
    let (b, wb) = h.ray_batch(32, w, 1e-10, 3000, 4).unwrap();
    assert_eq!((wa, a.as_slice()), (1, b.as_slice()));
    assert!(wb >= 1 && wb <= 4);
    assert!(matches!(a[10], Err(Error::Measure)) && a[11].is_ok());
    assert_eq!(h.ray_batch(2, w, 1e-10, 1600, 4).unwrap().1, 1);
}
#[test]
fn native_replay_runs_without_an_interpreter() {
    use std::path::Path;
    use std::process::Command;
    let fixture=Path::new(env!("CARGO_MANIFEST_DIR")).join("../../research/rec_r3o_grid_frontiers_20261019/reused_h_trace_001/producer_inputs/independent_integer_z_history.csv");
    let exe = env!("CARGO_BIN_EXE_rec_r1_replay");
    for args in [
        vec!["controls"],
        vec!["reference", fixture.to_str().unwrap()],
    ] {
        let out = Command::new(exe)
            .env("PATH", "")
            .args(&args)
            .output()
            .unwrap();
        assert!(
            out.status.success(),
            "{args:?}: {}",
            String::from_utf8_lossy(&out.stderr)
        );
    }
}
