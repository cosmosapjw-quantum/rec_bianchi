use rec_microphysics::rec_integrated::{atom, causal, geometry, material};
fn main() -> Result<(), String> {
    for n in [1usize, 20, 32, 40] {
        for (l, ll) in [(0, 1), (n / 2, n / 2 + 1), (n - 1, n)] {
            if l >= n || l.abs_diff(ll) != 1 {
                continue;
            }
            for e in [0.001, 0.03, 0.2] {
                match atom::radial(n, l, ll, e) {
                    Ok(v) => println!("RADIAL,{n},{l},{ll},{e},{v:.17e}"),
                    Err(e) => println!("RADIAL_REFUSED,{n},{l},{ll},{e}"),
                }
            }
        }
    }
    let tr = 3028.0305;
    let tm = 3028.00076875172;
    let nh = 260164902.71003368;
    let x = 0.15983183721435287;
    let dt = 2.651117307017614e-6 / 5.214431336164313e-14;
    for a in 0..3 {
        for t in [tr, if a == 0 { tm } else { tr * 1.00001 }] {
            let z = material::ground(a, t, tr, 192)?;
            println!(
                "GROUND,{a},{t},{z:?},DB,{:.16e},{:.16e}",
                z.alpha_eq / (z.saha * z.beta) - 1.,
                z.k_eq / (z.saha * z.beta_e) - 1.
            );
        }
    }
    for n in [128, 256, 1024, 2048] {
        for t in [tm, tr, tr * 1.00001] {
            let (q, g) = material::free_free(t, tr, 0., n)?;
            println!(
                "FF,{n},{t},{q:.16e},{g:.16e},energy_eV_H,{:.16e}",
                q * nh * x * x * dt
            );
        }
    }
    for k in 0..2 {
        let z = material::rct_nominal(k, tm, nh, x, 1e-8)?;
        println!(
            "RCT,nominal_only,{k},events_per_H,{:.16e},available_binding_eV_H,{:.16e}",
            z.0 * dt,
            z.1 * dt
        );
    }
    let a = causal::receiver_audit()?;
    println!("RECEIVER,{a:?}");
    assert!(a[0] < 1e-8 && a[1] < 1e-10 && a[4] == a[5]);
    let a = causal::delay_audit();
    println!("DELAY_ADJOINT,{a:?}");
    assert!((a[1] - a[2]).abs() < 1e-10 && a[4] < 1e-7);
    let a = causal::memory_audit()?;
    println!("QF_MEMORY,{a:?}");
    assert!(a[0] < 1e-12 && a[1] > 1e-8 && a[2] < 1e-12);
    for steps in [100, 200, 400] {
        let a = geometry::witness(steps, 64);
        println!("RKTE,{steps},{a:?}");
        assert!(a[2].abs() < 1e-6 && a[3].abs() < 1e-6 && a[4] < 1e-9);
    }
    let a = geometry::tilt()?;
    println!("TILT,{a:?}");
    assert!(a[0] < 1e-12 && a[1] < 1e-12 && a[2] < 1e-12 && a[5] > 0.);
    let m = [1., 0.5, 1. / 3.];
    let b = causal::bernstein(m)?;
    println!("BERNSTEIN,{b:?}");
    assert!(b.iter().all(|v| (v - 1.).abs() < 1e-12));
    Ok(())
}
