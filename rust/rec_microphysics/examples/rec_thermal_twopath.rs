use rec_microphysics::rec_integrated::autonomous::{compare_absorption, compare_capture};
fn main() -> Result<(), Box<dyn std::error::Error>> {
    let arg: Vec<_> = std::env::args().collect();
    match arg.get(1).map(String::as_str) {
        Some("atom") if arg.len() == 4 => {
            let n: usize = arg[2].parse()?;
            let q: usize = arg[3].parse()?;
            println!("n,q,r,i,alpha,mean_ev,ret_ev_m3_s,canonical_alpha,canonical_mean_ev");
            for x in compare_capture(n, q, 3028.0305, &[0.99999, 1., 1.00001])? {
                let (a, k) = x
                    .canonical
                    .map(|(a, k)| (format!("{a:.16e}"), format!("{k:.16e}")))
                    .unwrap_or_default();
                println!(
                    "{n},{q},{:.16e},{},{:.16e},{:.16e},{:.16e},{a},{k}",
                    x.ratio, x.interface, x.alpha, x.mean_ev, x.return_ev_m3_s
                );
            }
        }
        Some("interpolate") if arg.len() == 2 => {
            println!("r,i,alpha_rel,mean_rel,return_error_ev_m3_s");
            for x in
                rec_microphysics::rec_integrated::autonomous::compare_interpolation(20, 3028.0305)?
            {
                println!(
                    "{:.16e},{},{:.16e},{:.16e},{:.16e}",
                    x[0], x[1], x[2], x[3], x[4]
                );
            }
        }
        Some("angle") if arg.len() == 2 => {
            println!("E,beta,p4,L,q,l,ray,mode");
            for (e, b) in [
                (20., 0.),
                (20., 0.1),
                (13.7, 0.02),
                (13.7, -0.02),
                (20., 0.001),
                (20., -0.001),
                (20., 0.0005),
                (20., -0.0005),
            ] {
                for amp in [0., 0.5] {
                    for l in [2, 4, 8, 16, 32, 48] {
                        for q in [64, 96, 128] {
                            let c = compare_absorption(b, e, 1e22, amp, l, q)?;
                            for j in 0..=l.min(4) {
                                println!(
                                    "{e},{b},{amp},{l},{q},{j},{:.16e},{:.16e}",
                                    c.directional[j], c.hierarchy[j]
                                );
                            }
                        }
                    }
                }
            }
        }
        _ => {
            return Err("usage: rec_thermal_twopath atom SHELLS ORDER | interpolate | angle".into());
        }
    }
    Ok(())
}
