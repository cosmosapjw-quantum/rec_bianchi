use rec_microphysics::rec_integrated::{line::*, math::sum};
fn main() -> Result<(), String> {
    let a: Vec<_> = std::env::args().collect();
    let scale: f64 = a[1].parse().unwrap();
    let span = 0.05;
    let table = RateGrid::new(20)?;
    let g = Graph::new(8, 140)?;
    let mut s = initial_state(&g, &table, span)?;
    let mut h = span / 320.;
    let (mut tries, mut fails, mut calls, mut acc) = (0, 0, 0, 0);
    println!(
        "u,x,T_K,Tr_K,hot,N,err,number_res,energy_res,thermal_eV_H,atomic_ledger,accepted_halves,tries,calls,failed_trials"
    );
    println!(
        "{:.17e},{:.17e},{:.17e},{:.17e},{:.17e},{:.17e},0,0,0,0,0,0,0,0,0",
        s.u,
        s.x,
        s.t,
        2.7255 * (-s.u).exp(),
        s.t - 2.7255 * (-s.u).exp(),
        sum(s.y.iter().copied())
    );
    while s.u < U0 - 1e-14 {
        if tries >= 30000 || h < 1e-11 {
            return Err(format!("adaptive cap tries={tries} u={}", s.u));
        }
        h = h.min(U0 - s.u);
        tries += 1;
        let z = (|| -> Result<(Step, Step, Step), String> {
            let coarse = step(&g, &table, &s, s.u + h)?;
            calls += coarse.calls;
            let left = step(&g, &table, &s, s.u + h / 2.)?;
            calls += left.calls;
            let right = step(&g, &table, &left.state, s.u + h)?;
            calls += right.calls;
            Ok((coarse, left, right))
        })();
        let (coarse, left, right) = match z {
            Ok(v) => v,
            Err(e) => {
                fails += 1;
                h *= 0.5;
                eprintln!("REFUSE {tries} {e}");
                continue;
            }
        };
        let b = &right.state;
        let c = &coarse.state;
        let er = ((b.x - c.x).abs() / (scale * 1e-7))
            .max((b.t - c.t).abs() / (scale * 1e-3))
            .max(
                sum(b.y.iter().zip(&c.y).map(|(v, w)| (v - w).abs()))
                    / (scale * 1e-3 * sum(b.y.iter().map(|v| v.abs())).max(1e-12)),
            );
        if !er.is_finite() {
            return Err("nonfinite estimate".into());
        }
        if er <= 1. {
            for p in [&left, &right] {
                acc += 1;
                let z = &p.state;
                let tr = 2.7255 * (-z.u).exp();
                println!(
                    "{:.17e},{:.17e},{:.17e},{:.17e},{:.17e},{:.17e},{:.17e},{:.17e},{:.17e},{:.17e},{:.17e},{acc},{tries},{calls},{fails}",
                    z.u,
                    z.x,
                    z.t,
                    tr,
                    z.t - tr,
                    sum(z.y.iter().copied()),
                    er,
                    p.number_res,
                    p.energy_res,
                    p.thermal.energy_residual,
                    p.atomic_ledger
                );
            }
            s = right.state;
            h = (h * (0.9 / er.max(1e-12).sqrt()).clamp(0.5, 2.)).min(span / 160.);
        } else {
            fails += 1;
            h *= (0.9 / er.sqrt()).clamp(0.1, 0.8);
        }
    }
    eprintln!(
        "DONE accepted_halves={acc} attempts={tries} rejected={fails} returned_inner_calls={calls}"
    );
    Ok(())
}
