//! BASS R153 V9: Saha equilibrium of H/He and the early BASS ionization table.
use rec_microphysics::hydrogen_peebles::{HYREC_EI_EV, HYREC_KB_EV_K, HYREC_SAHA_PER_CM3_EV32};
use rec_microphysics::saha::{
    Composition, HE1_IONIZATION_EV, HE2_IONIZATION_EV, SahaError, bass_table, saha_equilibrium,
};
use std::path::Path;

fn saha_ratio(n_h_m3: f64, t_k: f64, chi_ev: f64) -> f64 {
    let t = HYREC_KB_EV_K * t_k;
    HYREC_SAHA_PER_CM3_EV32 * 1e6 * t.powf(1.5) * (-chi_ev / t).exp() / n_h_m3
}

fn history() -> Vec<(f64, f64)> {
    let path = Path::new(env!("CARGO_MANIFEST_DIR")).join(
        "../../research/rec_r3o_grid_frontiers_20261019/reused_h_trace_001/producer_inputs/independent_integer_z_history.csv",
    );
    let text = std::fs::read_to_string(path).unwrap();
    text.lines()
        .skip(1)
        .filter(|l| !l.is_empty())
        .map(|l| {
            let mut f = l.split(',');
            (
                f.next().unwrap().parse().unwrap(),
                f.next().unwrap().parse().unwrap(),
            )
        })
        .collect()
}

#[test]
fn equilibrium_satisfies_the_three_saha_relations_and_neutrality() {
    let c = Composition::rec_reference();
    for z in [
        150.0_f64, 900.0, 1300.0, 1700.0, 2300.0, 3000.0, 5000.0, 6500.0, 8000.0, 2e4, 1e6,
    ] {
        let n = c.n_h0_m3 * (1.0 + z).powi(3);
        let t = c.t_cmb_k * (1.0 + z);
        let s = saha_equilibrium(n, t, c.f_he).unwrap();
        assert!((s.xe - (s.x_hii + s.x_heii + 2.0 * s.x_heiii)).abs() < 1e-15);
        assert!(s.xe >= 0.0 && s.xe <= 1.0 + 2.0 * c.f_he);
        assert!(
            s.x_heii >= 0.0 && s.x_heiii >= 0.0 && s.x_heii + s.x_heiii <= c.f_he * (1.0 + 1e-15)
        );
        // Each relation in the product form that is finite in every regime.
        let x_hi = 1.0 - s.x_hii;
        let x_hei = c.f_he - s.x_heii - s.x_heiii;
        let ratios = [
            saha_ratio(n, t, HYREC_EI_EV),
            4.0 * saha_ratio(n, t, HE1_IONIZATION_EV),
            saha_ratio(n, t, HE2_IONIZATION_EV),
        ];
        let checks = [
            (s.x_hii * s.xe, x_hi * ratios[0], 1.0),
            (s.x_heii * s.xe, x_hei * ratios[1], c.f_he),
            (s.x_heiii * s.xe, s.x_heii * ratios[2], c.f_he),
        ];
        for (k, (lhs, rhs, abundance)) in checks.iter().enumerate() {
            // Complements such as 1 - x_HII carry an absolute rounding error of a
            // few ulp of the abundance, multiplied by the (possibly large) ratio.
            let scale = lhs.abs().max(rhs.abs());
            let floor = 8e-16 * abundance * ratios[k];
            assert!(
                (lhs - rhs).abs() <= 1e-10 * scale + floor,
                "z {z} relation {k}: {lhs:e} vs {rhs:e}"
            );
        }
    }
}

#[test]
fn limits_monotonicity_and_domain() {
    let c = Composition::rec_reference();
    let full = 1.0 + 2.0 * c.f_he;
    let hot = c.at_redshift(1e5).unwrap();
    assert!((hot.xe - full).abs() < 1e-12 && (hot.x_hii - 1.0).abs() < 1e-13);
    let cold = c.at_redshift(200.0).unwrap();
    assert!(cold.xe < 1e-20);
    // Pure hydrogen closed form x^2/(1 - x) = r.
    let (n, t) = (c.n_h0_m3 * 1401.0_f64.powi(3), c.t_cmb_k * 1401.0);
    let r = saha_ratio(n, t, HYREC_EI_EV);
    let closed = 2.0 * r / (r + (r * r + 4.0 * r).sqrt());
    let h_only = saha_equilibrium(n, t, 0.0).unwrap();
    assert!((h_only.xe - closed).abs() < 4e-16 * closed.max(1.0));
    // x_e increases with temperature at fixed density.
    let mut previous = 0.0;
    for k in 0..400 {
        let t = 2000.0 * 1.012_f64.powi(k);
        let x = saha_equilibrium(n, t, c.f_he).unwrap().xe;
        assert!(x >= previous - 1e-15, "T {t}");
        previous = x;
    }
    assert!((previous - full).abs() < 1e-9);
    for bad in [
        saha_equilibrium(0.0, 3000.0, 0.08),
        saha_equilibrium(1e9, -1.0, 0.08),
        saha_equilibrium(1e9, 3000.0, 1.0),
        saha_equilibrium(f64::NAN, 3000.0, 0.08),
    ] {
        assert_eq!(bad, Err(SahaError::Domain));
    }
}

/// The committed HyRec history uses He III Saha at its start; the independent
/// equilibrium must reproduce it there (constants differ slightly).
#[test]
fn agrees_with_the_committed_hyrec_history_in_its_saha_phase() {
    let c = Composition::rec_reference();
    let hist = history();
    assert_eq!(hist.len(), 8001);
    // Measured: -8.6e-9 (z = 8000), -5.6e-8, -4.8e-7, -5.5e-6, -4.3e-5 (z = 6000);
    // the difference grows with the recombined He III fraction (0.15% of it at
    // z = 6000), so the table joins at the top of the history only.
    for (z, gate) in [
        (8000.0, 2e-8),
        (7500.0, 1e-7),
        (7000.0, 1e-6),
        (6500.0, 1e-5),
        (6000.0, 1e-4),
    ] {
        let reference = hist.iter().find(|row| row.0 == z).unwrap().1;
        let x = c.at_redshift(z).unwrap().xe;
        println!(
            "V9 z {z}: saha {x:.12} hyrec {reference:.12} diff {:e}",
            x - reference
        );
        assert!((x - reference).abs() < gate, "z {z}");
    }
}

#[test]
fn early_table_joins_without_smoothing_and_keeps_history_knots() {
    let c = Composition::rec_reference();
    let hist = history();
    let (table, report) = bass_table(1e5, 0.0, 0.005, &hist, &c).unwrap();
    assert_eq!(table[0].0, 0.0);
    assert!(table.windows(2).all(|w| w[1].0 > w[0].0));
    assert_eq!(report.z_join, Some(8000.0));
    assert_eq!(report.history_knots, 8001);
    assert!((table.last().unwrap().0 - (1e5_f64 + 1.0).ln()).abs() < 1e-12);
    assert_eq!(
        table.last().unwrap().1,
        hist.iter().find(|r| r.0 == 0.0).unwrap().1
    );
    assert!((report.xe_emit - (1.0 + 2.0 * c.f_he)).abs() < 1e-12);
    assert!(report.jump_at_join.abs() < 2e-8);
    println!("V9 join jump at z = 8000: {:e}", report.jump_at_join);
    // History knots are copied bit for bit.
    let top = hist.iter().find(|r| r.0 == 8000.0).unwrap().1;
    assert!(table.iter().any(|row| row.1 == top));
    // A start inside the history has no Saha prefix and interpolates the first knot.
    let (inside, r2) = bass_table(1100.5, 20.0, 0.005, &hist, &c).unwrap();
    assert_eq!(r2.z_join, None);
    assert_eq!(r2.saha_knots, 0);
    let (a, b) = (
        hist.iter().find(|r| r.0 == 1101.0).unwrap().1,
        hist.iter().find(|r| r.0 == 1100.0).unwrap().1,
    );
    assert!((inside[0].1 - 0.5 * (a + b)).abs() < 1e-16);
    assert!((inside.last().unwrap().0 - (1101.5_f64 / 21.0).ln()).abs() < 1e-13);
    // Fail closed outside the history or for malformed input.
    assert!(bass_table(1e5, 0.0, 0.005, &hist[..10], &c).is_err());
    assert!(bass_table(10.0, 20.0, 0.005, &hist, &c).is_err());
    assert!(bass_table(1e5, 0.0, 0.0, &hist, &c).is_err());
}

#[test]
fn redshift_cli_qualifies_temperature_ownership_and_clock() {
    use std::{fs, process::Command};
    let dir = std::env::temp_dir().join(format!("rec_r1_export_{}", std::process::id()));
    fs::create_dir_all(&dir).unwrap();
    let file = dir.join("history.csv");
    let run = |args: &[&str]| {
        Command::new(env!("CARGO_BIN_EXE_rec_early_history"))
            .arg("--history")
            .arg(&file)
            .args(args)
            .output()
            .unwrap()
    };
    fs::write(&file, "z,xe,Tm_K\n0,0.01,17\n5,1.05,123\n").unwrap();
    // z=5 sits at a reverse-log upward roundoff for z_emit=10 on this fixture.
    let result = run(&["--z-emit", "10", "--columns", "z"]);
    assert!(
        result.status.success(),
        "{}",
        String::from_utf8_lossy(&result.stderr)
    );
    let rows = String::from_utf8(result.stdout).unwrap();
    let parsed: Vec<Vec<f64>> = rows
        .lines()
        .skip(1)
        .map(|l| l.split('\t').map(|c| c.parse().unwrap()).collect())
        .collect();
    assert_eq!(parsed[0], vec![10., parsed[0][1], 2.7255 * 11.]);
    assert_eq!(parsed[parsed.len() - 2], vec![5., 1.05, 123.]);
    assert_eq!(parsed.last().unwrap(), &vec![0., 0.01, 17.]);
    let report = String::from_utf8(result.stderr).unwrap();
    for field in [
        "supplied_history",
        "saha_equilibrium",
        "proper_n_e/proper_n_H",
        "N=ln[(1+z_emit)/(1+z)]",
        "linear_in_z_exact_interior_knots",
        "Y_He_0.2454_He_to_H_mass_ratio_3.97153",
    ] {
        assert!(report.contains(field), "{field}: {report}");
    }
    let clipped = run(&[
        "--z-emit",
        "4",
        "--z-end",
        "1",
        "--columns",
        "z",
        "--f-he",
        "0.09",
    ]);
    assert!(clipped.status.success());
    let clipped_report = String::from_utf8(clipped.stderr).unwrap();
    assert!(clipped_report.contains("explicit_He_to_H_number_ratio"));
    assert!(clipped_report.contains(r#""emit_provider":"supplied_history""#));
    assert!(clipped_report.contains(r#""supplied_rows":2"#));
    assert!(clipped_report.contains(&format!(r#""T_gamma_emit_K":{:.17e}"#, 2.7255 * 5.)));
    let rows = String::from_utf8(clipped.stdout).unwrap();
    let temps: Vec<f64> = rows
        .lines()
        .skip(1)
        .map(|l| l.split('\t').nth(2).unwrap().parse().unwrap())
        .collect();
    assert!(clipped_report.contains(&format!(r#""T_b_emit_K":{:.17e}"#, temps[0])));
    assert!((temps[0] - 101.8).abs() < 2e-14 && (temps[1] - 38.2).abs() < 2e-14);

    fs::write(&file, "z,xe\n0,0.01\n5,1.05\n").unwrap();
    let legacy = run(&["--z-emit", "10"]);
    let explicit = run(&["--z-emit", "10", "--columns", "eta"]);
    assert!(legacy.status.success() && explicit.status.success());
    assert_eq!(legacy.stdout, explicit.stdout);
    let missing = run(&["--z-emit", "10", "--columns", "z"]);
    assert!(!missing.status.success() && missing.stdout.is_empty());
    assert!(String::from_utf8(missing.stderr).unwrap().contains("Tm_K"));
    let pure = run(&["--z-emit", "10", "--z-end", "7", "--columns", "z"]);
    assert!(pure.status.success());
    let end = String::from_utf8(pure.stdout).unwrap();
    let last: Vec<f64> = end
        .lines()
        .last()
        .unwrap()
        .split('\t')
        .map(|x| x.parse().unwrap())
        .collect();
    assert_eq!((last[0], last[2]), (7.0, 2.7255 * 8.0));
    for bad in ["NaN", "-1", "inf"] {
        fs::write(&file, format!("z,xe,Tm_K\n0,0.01,{bad}\n5,1.05,123\n")).unwrap();
        let result = run(&["--z-emit", "10", "--columns", "z"]);
        assert!(!result.status.success() && result.stdout.is_empty());
    }
    fs::remove_dir_all(dir).unwrap();
}

#[test]
fn endpoint_start_preserves_an_exact_near_neutral_stock() {
    let h = [(0.0, 1.0), (5.0, 1e-17)];
    let (rows, _) = bass_table(5.0, 0.0, 0.01, &h, &Composition::rec_reference()).unwrap();
    assert_eq!(rows[0], (0.0, 1e-17));
}
