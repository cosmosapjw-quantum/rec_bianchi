//! Write a BASS `--ionization` table (eta, x_e per H) that starts above the
//! committed HyRec history: Saha equilibrium owns z > z_join (the highest
//! history redshift), the supplied history owns the rest (BASS R153 THEORY D5).
//!
//!   rec_early_history --history HISTORY.csv --z-emit Z [--z-end 0]
//!       [--saha-dlna 0.005] [--n-h0-m3 X] [--t-cmb-k T] [--f-he F]
//!       [--columns eta|z] > table.tsv 2> report.json
//!
//! Redshift output includes supplied matter temperatures (Tm_K) and the declared
//! equilibrium control on the Saha prefix. Both formats share the same event grid.
//!
//! HISTORY.csv has a header with columns `z` and `xe` (e.g. the committed
//! `independent_integer_z_history.csv`). The report lists the join difference and
//! the anchors a BASS run needs at emission: the hydrogen density and the Hubble
//! rate of the REC reference cosmology (`rec_owned_history` constants).
use rec_microphysics::saha::{Composition, HistoryCoordinate, bass_table_in_coordinate};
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
            "columns",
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
    let coordinate = match opt.get("columns").map(String::as_str).unwrap_or("eta") {
        "eta" => HistoryCoordinate::Efold,
        "z" => HistoryCoordinate::Redshift,
        _ => return Err("--columns must be eta or z".into()),
    };
    if !(composition.n_h0_m3.is_finite()
        && composition.n_h0_m3 > 0.0
        && composition.t_cmb_k.is_finite()
        && composition.t_cmb_k > 0.0
        && (0.0..1.0).contains(&composition.f_he))
    {
        return Err("invalid physical composition or temperature".into());
    }
    let tc = if coordinate == HistoryCoordinate::Redshift {
        column("Tm_K").ok()
    } else {
        None
    };
    let mut temperatures = Vec::new();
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
        let z = field(cz)?;
        history.push((z, field(cx)?));
        if let Some(c) = tc {
            let temp = field(c)?;
            if !(temp.is_finite() && temp > 0.0) {
                return Err(format!(
                    "invalid positive finite Tm_K on history row {}",
                    i + 2
                ));
            }
            temperatures.push((z, temp));
        }
    }
    let (table, report) =
        bass_table_in_coordinate(z_emit, z_end, dlna, &history, &composition, coordinate)?;
    let mut temperature_emit = None;
    let format = match coordinate {
        HistoryCoordinate::Efold => {
            println!("eta\txe_per_H");
            for (eta, xe) in &table {
                println!("{eta:.17e}\t{xe:.17e}");
            }
            "eta"
        }
        HistoryCoordinate::Redshift => {
            if report.saha_knots < table.len() && tc.is_none() {
                return Err("supplied history needs Tm_K for --columns z".into());
            }
            temperatures.sort_by(|a, b| a.0.total_cmp(&b.0));
            println!("z\txe_per_H\tT_b_K");
            for (i, &(z, xe)) in table.iter().enumerate() {
                let t = if i < report.saha_knots {
                    composition.t_cmb_k * (1.0 + z)
                } else {
                    match temperatures.binary_search_by(|p| p.0.partial_cmp(&z).unwrap()) {
                        Ok(j) => temperatures[j].1,
                        Err(j) if j > 0 && j < temperatures.len() => {
                            let (a, ta) = temperatures[j - 1];
                            let (b, tb) = temperatures[j];
                            let f = (z - a) / (b - a);
                            (1.0 - f) * ta + f * tb
                        }
                        Err(_) => return Err("temperature outside supplied interval".into()),
                    }
                };
                if i == 0 {
                    temperature_emit = Some(t);
                }
                println!("{z:.17e}\t{xe:.17e}\t{t:.17e}");
            }
            "z"
        }
    };
    let mass = if opt.contains_key("f-he") {
        "explicit_He_to_H_number_ratio"
    } else {
        "Y_He_0.2454_He_to_H_mass_ratio_3.97153"
    };
    let a1 = 1.0 + z_emit;
    let t_gamma_emit = composition.t_cmb_k * a1;
    let t_b_emit = temperature_emit.map_or("null".to_owned(), |t| format!("{t:.17e}"));
    let supplied_rows = table.len() - report.saha_knots;
    let emit_provider = if report.saha_knots == 0 {
        "supplied_history"
    } else {
        "saha_equilibrium"
    };

    eprintln!(
        "{{\"schema\":\"rec.r153.early_history/1\",\"columns\":\"{format}\",\"supplied_rows\":{supplied_rows},\"emit_provider\":\"{emit_provider}\",\"T_gamma_emit_K\":{t_gamma_emit:.17e},\"T_b_emit_K\":{t_b_emit},\"clock\":\"N=ln[(1+z_emit)/(1+z)];z=a_ref/a-1\",\"xe_definition\":\"proper_n_e/proper_n_H\",\"Tb_unit\":\"K\",\"history_provider\":\"supplied_history\",\"prefix_provider\":\"saha_equilibrium\",\"history_interpolation\":\"linear_in_z_exact_interior_knots\",\"mass_convention\":\"{mass}\",\"z_emit\":{z_emit:e},\"z_end\":{z_end:e},\"z_join\":{},\"jump_at_join\":{:e},\"saha_knots\":{},\"history_knots\":{},\"xe_emit\":{:.17e},\"xe_end\":{:.17e},\"full_ionization_xe\":{:.17e},\"n_h0_m3\":{:.17e},\"t_cmb_k\":{:.17e},\"f_he\":{:.17e},\"n_h_emit_m3\":{:.17e},\"t_emit_k\":{:.17e},\"reference_h_emit_s\":{:.17e}}}",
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
