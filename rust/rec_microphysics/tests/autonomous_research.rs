use rec_microphysics::rec_integrated::autonomous::*;
#[test]
fn actual_native_16_source_parity() {
    let a = reference_audit().unwrap();
    assert_eq!(a.len(), 16);
    for z in a {
        assert!(z[0] < 2e-7, "stock parity {:?}", z);
        assert!(z[1] < 2e-7, "outgoing parity {:?}", z);
        assert!(z[2] < 2e-10, "gas residual {:?}", z);
        assert!(z[3] < 2e-6, "thermal K {:?}", z);
    }
}
#[test]
fn positive_moments_and_signed_receiver() {
    let m = [1., 0.5, 0.3333333333333333];
    let c = positive_history(m, 0.).unwrap();
    assert!((c[0] - 1.).abs() < 1e-14);
    assert!(c[1..].iter().all(|x| x.abs() < 1e-12));
    assert!(positive_history([-1., 0., 0.], 0.).is_err());
    let a = memory_audit().unwrap();
    assert!(a[0] < 1e-10);
}
#[test]
fn actual_delayed_sources_and_local_implicit_response() {
    let z = actual_memory_audit().unwrap();
    assert_eq!(z.len(), 2);
    for v in z {
        assert!(
            v[2] < 3e-9 && v[3] < 2e-10 && v[4] < 1e-12 && v[7] < 1e-12,
            "{v:?}"
        );
    }
    for v in local_response_audit().unwrap() {
        assert!(v[6] < 1e-12 && v[7] < 2e-6, "{v:?}");
    }
}
#[test]
fn real_ground_spectrum_and_frame_ledger() {
    for v in continuum_run(64, 64).unwrap().chunks_exact(14) {
        assert!((v[4] + v[5] + v[6] + v[7] - 1.).abs() < 1e-11);
        assert!((v[3] - v[8] - v[9] - v[10] - v[11]).abs() < 2e-10);
        assert!(v[12] < 1e-13 && v[13] < 1e-12);
    }
    let z = continuum_audit().unwrap();
    for v in z.chunks_exact(7) {
        assert!(v[4] < 1e-12 && v[5] < 1e-13 && v[6] < 1e-12);
    }
    assert!(z[3].abs() < 1e-12 && z[10].abs() > 0.01);
    for v in moving_cell(128).unwrap() {
        assert!(v[7].abs() < 1e-12 && v[8].abs() < 1e-12 && v[9] < 1e-5);
    }
}
#[test]
fn positive_stiff_ff_and_heat() {
    let rows = ff_cell_audit(1024).unwrap();
    assert_eq!(rows.len(), 3);
    for v in &rows {
        assert!(v[5].abs() < 1e-12 && v[6] >= 0. && v[7] > 1e5);
    }
    assert!(rows[0][2] > rows[0][1] && rows[0][2] < 0.);
    assert!(rows[2][2] < rows[2][1] && rows[2][2] > 0.);
    assert_eq!(rows[1][3], 0.);
}
