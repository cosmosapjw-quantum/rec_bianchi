//! Native finite-history replay. Input redshift is the reference scale-factor chart.
use rec_microphysics::optical_readout::History;
use std::{env, fs, hint::black_box, time::Instant};

#[derive(Clone, Copy)]
struct Row {
    z: f64,
    xe: f64,
    temp: f64,
}

fn rows(path: &str, sep: char, names: [&str; 3]) -> Result<Vec<Row>, String> {
    let text = fs::read_to_string(path).map_err(|e| e.to_string())?;
    let mut lines = text.lines();
    let header: Vec<_> = lines
        .next()
        .ok_or("empty table")?
        .split(sep)
        .map(str::trim)
        .collect();
    let mut index = [0; 3];
    for (i, name) in names.iter().enumerate() {
        index[i] = header
            .iter()
            .position(|v| v == name)
            .ok_or_else(|| format!("missing {name}"))?;
    }
    let mut result = Vec::new();
    for (k, line) in lines.filter(|s| !s.trim().is_empty()).enumerate() {
        let mut values = [f64::NAN; 3];
        for (i, s) in line.split(sep).enumerate() {
            for (j, &pos) in index.iter().enumerate() {
                if i == pos {
                    values[j] = s.trim().parse().map_err(|_| format!("bad row {}", k + 2))?;
                }
            }
        }
        let [z, xe, temp] = values;
        if !(z.is_finite()
            && z >= 0.
            && xe.is_finite()
            && xe >= 0.
            && temp.is_finite()
            && temp > 0.)
        {
            return Err(format!("nonphysical row {}", k + 2));
        }
        result.push(Row { z, xe, temp });
    }
    if result.len() < 2 {
        return Err("insufficient history".into());
    }
    Ok(result)
}
fn history(path: &str) -> Result<Vec<Row>, String> {
    let mut h = rows(path, ',', ["z", "xe", "Tm_K"])?;
    h.sort_by(|a, b| a.z.total_cmp(&b.z));
    if h.windows(2).any(|p| p[0].z >= p[1].z) {
        return Err("duplicate redshift".into());
    }
    Ok(h)
}
fn optical_grid(path: &str) -> Result<History, String> {
    let h = history(path)?;
    let k: Vec<_> = h
        .iter()
        .filter(|r| (950.0..=1250.0).contains(&r.z))
        .map(|r| (r.z, r.xe))
        .collect();
    if k.len() != 301 || k[0].0 != 950. || k[300].0 != 1250. {
        return Err("reference fixture needs 301 knots, 950 through 1250".into());
    }
    History::new(k).map_err(|e| format!("{e:?}"))
}
const C_SIGMA_N0: f64 = 299792458.0 * 6.6524587321e-29 * 11.223846333047 * 0.0224 * (1. - 0.2454);
const RAD: f64 = 4.48162687719e-7
    * 2.7255
    * 2.7255
    * 2.7255
    * 2.7255
    * (1. + 0.227107317660239 * 3.03821934419124);
fn weight(z: f64) -> f64 {
    let a = 1. + z;
    let a2 = a * a;
    let h = 3.2407792896393e-18
        * (0.14309694000000003 * a2 * a + RAD * a2 * a2 + 0.31113726660800006).sqrt();
    C_SIGMA_N0 * a2 / h
}
fn gauss_and_log(g: &History) -> (f64, f64) {
    const GL: [(f64, f64); 4] = [
        (-0.8611363115940526, 0.34785484513745385),
        (-0.3399810435848563, 0.6521451548625461),
        (0.3399810435848563, 0.6521451548625461),
        (0.8611363115940526, 0.34785484513745385),
    ];
    let mut gauss = 0.;
    let mut log_chart = 0.;
    for p in g.knots().windows(2) {
        let [(a, x), (b, y)] = [p[0], p[1]];
        for (u, w) in GL {
            let t = (u + 1.) / 2.;
            gauss += (b - a) / 2. * w * weight(a + (b - a) * t) * ((1. - t) * x + t * y);
        }
        let du = (b.ln_1p() - a.ln_1p()) / 16.;
        let mut subtotal = 0.;
        for k in 0..=16 {
            let z = (a.ln_1p() + k as f64 * du).exp_m1();
            let sc = if k == 0 || k == 16 {
                1.
            } else if k % 2 == 0 {
                2.
            } else {
                4.
            };
            subtotal += sc * (1. + z) * weight(z) * (x + ((z - a) / (b - a)) * (y - x));
        }
        log_chart += du / 3. * subtotal;
    }
    (gauss, log_chart)
}
fn reference(path: &str) -> Result<(), String> {
    let g = optical_grid(path)?;
    let r = g
        .adaptive(weight, 1e-12, 100000)
        .map_err(|e| format!("{e:?}"))?;
    let (gl, u) = gauss_and_log(&g);
    if [gl, u, 4.767972353567355]
        .iter()
        .any(|t| (r.tau - t).abs() > 2e-13)
    {
        return Err("reference measures disagree".into());
    }
    println!(
        "{{\"cells\":300,\"tau\":{:.17e},\"gauss4\":{gl:.17e},\"log_simpson16\":{u:.17e},\"evaluations\":{},\"subdivisions\":{}}}",
        r.tau, r.evaluations, r.subdivisions
    );
    Ok(())
}
fn export(source: &str, produced: &str) -> Result<(), String> {
    let h = history(source)?;
    let z = rows(produced, '\t', ["z", "xe_per_H", "T_b_K"])?;
    let prefix = z.iter().take_while(|r| r.z > h.last().unwrap().z).count();
    if h.len() != 8001
        || prefix != 45
        || z.len() != prefix + h.len()
        || z.windows(2).any(|p| p[0].z <= p[1].z)
    {
        return Err("reference source or event grid mismatch".into());
    }
    for row in &z[..prefix] {
        if row.temp != (1. + row.z) * 2.7255 {
            return Err("equilibrium thermal mismatch".into());
        }
    }
    for (a, b) in h.iter().rev().zip(&z[prefix..]) {
        if [a.z.to_bits(), a.xe.to_bits(), a.temp.to_bits()]
            != [b.z.to_bits(), b.xe.to_bits(), b.temp.to_bits()]
        {
            return Err("supplied knot changed".into());
        }
    }
    println!(
        "{{\"source_rows\":{},\"equilibrium_rows\":{prefix},\"bitwise_match\":true}}",
        h.len()
    );
    Ok(())
}
fn controls() -> Result<(), String> {
    let unit = History::new(vec![(0., 1.), (1., 1.)]).unwrap();
    let declared_weights: Vec<_> = (0..256).map(|k| k as f64 / 127.).collect();
    let mut affine = vec![0.; declared_weights.len()];
    unit.constant_batch(&declared_weights, &mut affine)
        .map_err(|e| format!("{e:?}"))?;
    if affine != declared_weights {
        return Err("affine SIMD lane".into());
    }
    let exponential = unit
        .adaptive(|t| (8. * (t - 1.)).exp(), 1e-11, 2000)
        .unwrap();
    if (exponential.tau + (-8f64).exp_m1() / 8.).abs() > 1e-11 || exponential.subdivisions == 0 {
        return Err("adaptive exponential witness".into());
    }
    let mut pairs = 0;
    let mut crossed = 0;
    for emit in [10u32, 100, 1000, 10000, 100000] {
        for join in 1..9000.min(emit) {
            pairs += 1;
            let a = 1. + f64::from(emit);
            let z = f64::from(join);
            if a * (-(a / (1. + z)).ln()).exp() - 1. > z {
                crossed += 1;
            }
        }
    }
    if crossed == 0 {
        return Err("missing floating-point boundary witness".into());
    }

    let w = |t: f64| ((0..5).map(|k| t - k as f64 / 4.).product::<f64>()).powi(2);
    let unsplit = unit.adaptive(w, 1e-12, 10000).unwrap();
    let h = History::new(vec![(0., 1.), (0.125, 1.), (1., 1.)]).unwrap();
    let resolved = h.adaptive(w, 1e-14, 20000).unwrap();
    // Integrate product(4t-i)^2/4^10 using an exact integer polynomial.
    let mut coeff = [0i128; 11];
    coeff[0] = 1;
    for (degree, r) in (0..5).chain(0..5).enumerate() {
        for j in (0..=degree + 1).rev() {
            coeff[j] = if j == 0 { 0 } else { 4 * coeff[j - 1] } - i128::from(r) * coeff[j];
        }
    }
    let num: i128 = coeff
        .iter()
        .enumerate()
        .map(|(j, &c)| c * (27720 / (j + 1) as i128))
        .sum();
    let den = 27720 * 4i128.pow(10);
    let tau = (num as f64) / (den as f64);
    if num * 1419264 != 5 * den || unsplit.tau != 0. || (resolved.tau - tau).abs() > 1e-14 {
        return Err("alias witness failed".into());
    }
    // In t, integral (1+t)^2 dt=7/3. z=2/(1+t)-1 yields 8/(1+z)^4.
    let t = unit.adaptive(|s| (1. + s).powi(2), 1e-12, 10000).unwrap();
    let z = unit
        .adaptive(|s| 8. / (1. + s).powi(4), 1e-13, 100000)
        .unwrap();
    if (t.tau - 7. / 3.).abs() > 1e-12
        || (z.tau - t.tau).abs() > 1e-12
        || (2.5 - t.tau).abs() > 0.25
    {
        return Err("chart or chord bound".into());
    }
    println!(
        "{{\"affine_lanes\":256,\"exponential_tau\":{exp_tau:.17e},\"exponential_splits\":{exp_splits},\"roundoff_pairs\":{pairs},\"upward_roundoff\":{crossed},\"unresolved_tau\":{},\"unresolved_indicator\":{},\"exact_fraction\":\"5/1419264\",\"resolved_tau\":{:.17e},\"time_chart\":{:.17e},\"redshift_chart\":{:.17e},\"chord_error\":{:.17e},\"bound\":0.25}}",
        unsplit.tau,
        unsplit.indicator,
        resolved.tau,
        t.tau,
        z.tau,
        2.5 - t.tau,
        exp_tau = exponential.tau,
        exp_splits = exponential.subdivisions
    );
    Ok(())
}
fn bench(path: &str, rays: usize, workers: usize, repeats: usize) -> Result<(), String> {
    if rays < 2 || repeats == 0 {
        return Err("at least two rays and one timing required".into());
    }
    let g = optical_grid(path)?;
    let w = |i: usize, z: f64| {
        let beta = 0.15 * (z - 1100.) / 150.;
        let mu = 2. * (i as f64) / (rays - 1) as f64 - 1.;
        weight(z) * (1. - beta * mu) / (1. - beta * beta).sqrt()
    };
    let mut times = Vec::with_capacity(repeats);
    let mut signature = 0;
    let mut evals = 0;
    let mut actual = 0;
    for k in 0..=repeats {
        let start = Instant::now();
        let (batch, n) = g
            .ray_batch(rays, w, 1e-10, 10000, workers)
            .map_err(|e| format!("{e:?}"))?;
        let elapsed = start.elapsed();
        let mut hash = 14695981039346656037u64;
        let mut eval = 0;
        for row in black_box(batch) {
            let s = row.map_err(|e| format!("{e:?}"))?;
            hash = (hash ^ s.tau.to_bits()).wrapping_mul(1099511628211);
            eval += s.evaluations;
        }
        if k > 0 {
            if hash != signature {
                return Err("nonrepeatable result".into());
            }
            times.push(elapsed.as_secs_f64())
        }
        signature = hash;
        evals = eval;
        actual = n;
    }
    times.sort_by(f64::total_cmp);
    println!(
        "{{\"rays\":{rays},\"workers\":{actual},\"cell_count\":300,\"repeats\":{repeats},\"min_s\":{:.9},\"median_s\":{:.9},\"max_s\":{:.9},\"samples\":{evals},\"bit_signature\":\"{signature:016x}\"}}",
        times[0],
        times[times.len() / 2],
        times[times.len() - 1]
    );
    Ok(())
}
fn run() -> Result<(), String> {
    let a: Vec<String> = env::args().skip(1).collect();
    match a.iter().map(String::as_str).collect::<Vec<_>>().as_slice(){
        ["reference",p]=>reference(p), ["export",p,q]=>export(p,q),["controls"]=>controls(),
        ["bench",p,n,w,r]=>bench(p,n.parse().map_err(|_|"rays")?,w.parse().map_err(|_|"workers")?,r.parse().map_err(|_|"repeats")?),
        _=>Err("usage: rec_r1_replay reference HISTORY | export HISTORY Z_TABLE | controls | bench HISTORY RAYS WORKERS REPEATS".into())
    }
}
fn main() {
    if let Err(e) = run() {
        eprintln!("{e}");
        std::process::exit(1)
    }
}
