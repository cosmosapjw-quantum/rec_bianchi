use rec_microphysics::rec_integrated::atom::*;
fn main() {
    let args: Vec<_> = std::env::args().collect();
    let n: usize = args.get(1).map(|x| x.parse().unwrap()).unwrap_or(20);
    let tm = 3028.00076875172;
    let tr = 3028.0305;
    let a = Atom::new(n).unwrap();
    let now = std::time::Instant::now();
    for nq in [64, 128, 192] {
        for r in [tm / tr, 1., 1.00001] {
            let z = a.rates(tr * r, tr, nq).unwrap();
            println!(
                "ATOM,{n},{nq},{r:.16e},{:.16e},{:.16e},{:.16e},{:.16e},{:.16e},{:.16e},{:.16e},{:.16e},{:.16e},{:.16e}",
                z.alpha[0],
                z.alpha[1],
                z.k[0],
                z.k[1],
                z.beta[0],
                z.beta[1],
                z.rps,
                z.ret,
                z.partition,
                z.db
            );
        }
    }
    let err = (0..100)
        .map(|i| {
            let e = 10f64.powf(-5. + 7. * i as f64 / 99.);
            (sigma(1, 0, e).unwrap() / stobbe(e) - 1.).abs()
        })
        .fold(0_f64, f64::max);
    println!(
        "CHECK,A21,{:.16e},STOBBE,{err:.16e},SECONDS,{}",
        a21(),
        now.elapsed().as_secs_f64()
    );
}
