//! Write a BASS `--ionization` table (eta, x_e per H) that starts above the
//! committed HyRec history: Saha equilibrium owns z > z_join (the highest
//! history redshift), the supplied history owns the rest (BASS R153 THEORY D5).
//!
//!   rec_early_history --history HISTORY.csv --z-emit Z [--z-end 0]
//!       [--saha-dlna 0.005] [--n-h0-m3 X] [--t-cmb-k T] [--f-he F]
//!       > table.tsv 2> report.json
//!
//! HISTORY.csv has a header with columns `z` and `xe` (e.g. the committed
//! `independent_integer_z_history.csv`). The report lists the join difference and
//! the anchors a BASS run needs at emission: the hydrogen density and the Hubble
//! rate of the REC reference cosmology (`rec_owned_history` constants).
use rec_microphysics::saha::{Composition, bass_table};
use std::collections::BTreeMap;
use std::{env, fs};

/// Hubble rate [s^-1] of the REC reference cosmology at 1 + z = a1.
fn reference_hubble(a1: f64, t_cmb_k: f64) -> f64 {
    let om = 0.143_096_940_000_000_03;
    let od = 0.311_137_266_608_000_06;
    let or = 4.481_626_877_19e-7
        * t_cmb_k.powi(4)
        * (1.0 + 0.227_107_317_660_239 * 3.038_219_344_191_24);
    3.240_779_289_639_3e-18 * (om * a1.powi(3) + or * a1.powi(4) + od).sqrt()
}

fn run() -> Result<(), String> {
    let mut args = env::args().skip(1);
    let mut opt = BTreeMap::new();
    while let Some(k) = args.next() {
        let key = k
            .strip_prefix("--")
            .ok_or("expected named option")?
            .to_string();
        if ![
            "history",
            "z-emit",
            "z-end",
            "saha-dlna",
            "n-h0-m3",
            "t-cmb-k",
            "f-he",
        ]
        .contains(&key.as_str())
        {
            return Err(format!("unknown option {k}"));
        }
        let v = args.next().ok_or("missing option value")?;
        if opt.insert(key, v).is_some() {
            return Err(format!("repeated {k}"));
        }
    }
    let number = |k: &str, d: f64| -> Result<f64, String> {
        match opt.get(k) {
            Some(v) => v.parse::<f64>().map_err(|_| format!("invalid --{k}")),
            None => Ok(d),
        }
    };
    let reference = Composition::rec_reference();
    let composition = Composition {
        n_h0_m3: number("n-h0-m3", reference.n_h0_m3)?,
        t_cmb_k: number("t-cmb-k", reference.t_cmb_k)?,
        f_he: number("f-he", reference.f_he)?,
    };
    let z_emit = number("z-emit", f64::NAN)?;
    if !z_emit.is_finite() {
        return Err("missing --z-emit".into());
    }
    let z_end = number("z-end", 0.0)?;
    let dlna = number("saha-dlna", 0.005)?;
    let path = opt.get("history").ok_or("missing --history")?;
    let text = fs::read_to_string(path).map_err(|e| format!("{path}: {e}"))?;
    let mut lines = text.lines();
    let header: Vec<&str> = lines.next().ok_or("empty history")?.split(',').collect();
    let column = |name: &str| {
        header
            .iter()
            .position(|h| h.trim() == name)
            .ok_or(format!("history lacks column {name}"))
    };
    let (cz, cx) = (column("z")?, column("xe")?);
    let mut history = Vec::new();
    for (i, line) in lines.filter(|l| !l.trim().is_empty()).enumerate() {
        let f: Vec<&str> = line.split(',').collect();
        let field = |c: usize| -> Result<f64, String> {
            f.get(c)
                .ok_or(format!("short history row {}", i + 2))?
                .trim()
                .parse::<f64>()
                .map_err(|_| format!("invalid number on history row {}", i + 2))
        };
        history.push((field(cz)?, field(cx)?));
    }
    let (table, report) = bass_table(z_emit, z_end, dlna, &history, &composition)?;
    println!("eta\txe_per_H");
    for (eta, xe) in &table {
        println!("{eta:.17e}\t{xe:.17e}");
    }
    let a1 = 1.0 + z_emit;
    eprintln!(
        "{{\"schema\":\"rec.r153.early_history/1\",\"z_emit\":{z_emit:e},\"z_end\":{z_end:e},\"z_join\":{},\"jump_at_join\":{:e},\"saha_knots\":{},\"history_knots\":{},\"xe_emit\":{:.17e},\"xe_end\":{:.17e},\"full_ionization_xe\":{:.17e},\"n_h0_m3\":{:.17e},\"t_cmb_k\":{:.17e},\"f_he\":{:.17e},\"n_h_emit_m3\":{:.17e},\"t_emit_k\":{:.17e},\"reference_h_emit_s\":{:.17e}}}",
        report
            .z_join
            .map_or("null".to_string(), |z| format!("{z:e}")),
        report.jump_at_join,
        report.saha_knots,
        report.history_knots,
        report.xe_emit,
        report.xe_end,
        1.0 + 2.0 * composition.f_he,
        composition.n_h0_m3,
        composition.t_cmb_k,
        composition.f_he,
        composition.n_h0_m3 * a1.powi(3),
        composition.t_cmb_k * a1,
        reference_hubble(a1, composition.t_cmb_k),
    );
    Ok(())
}

fn main() {
    if let Err(e) = run() {
        eprintln!("rec_early_history: {e}");
        std::process::exit(1);
    }
}
