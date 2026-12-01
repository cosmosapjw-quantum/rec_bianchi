use rec_microphysics::rec_integrated::{line::*, math::*};
fn main() -> Result<(), String> {
    let a: Vec<_> = std::env::args().collect();
    let mode = a.get(1).map(|s| s.as_str()).unwrap_or("replay");
    if mode == "replay" {
        for (i, z) in replay()?.iter().enumerate() {
            println!("REPLAY,{},{:?}", i + 1, z);
        }
        return Ok(());
    }
    let n: usize = a[1].parse().unwrap();
    let g: usize = a[2].parse().unwrap();
    let span: f64 = a[3].parse().unwrap();
    let steps: usize = a[4].parse().unwrap();
    let mesh: usize = a.get(5).map(|v| v.parse().unwrap()).unwrap_or(8);
    let t = std::time::Instant::now();
    let tab = RateGrid::new(n)?;
    let graph = Graph::new(mesh, g)?;
    eprintln!(
        "TABLE,{n},seconds,{},graph,{:?}",
        t.elapsed().as_secs_f64(),
        graph.ts
    );
    let (i, rows) = prepare(&graph, &tab, span, steps)?;
    println!(
        "step,u,x,T_K,Nphot_per_H,number_res,centered_energy_res,gas_res,thermal_K,thermal_eV_H,recoil,owned,line_exchange,atomic_ledger,blue,red,iterations"
    );
    println!(
        "0,{:.16e},{:.16e},{:.16e},{:.16e},0,0,0,0,0,0,0,0,0,0,0,0",
        i.u,
        i.x,
        i.t,
        sum(i.y)
    );
    for (i, z) in rows.iter().enumerate() {
        let s = &z.state;
        println!(
            "{},{:.16e},{:.16e},{:.16e},{:.16e},{:.16e},{:.16e},{:.16e},{:.16e},{:.16e},{:.16e},{:.16e},{:.16e},{:.16e},{:.16e},{:.16e},{}",
            i + 1,
            s.u,
            s.x,
            s.t,
            sum(s.y.iter().copied()),
            z.number_res,
            z.energy_res,
            z.gas_res,
            z.thermal.temperature_residual_k,
            z.thermal.energy_residual,
            z.recoil,
            z.owned,
            z.line_exchange,
            z.atomic_ledger,
            z.blue,
            z.red,
            z.calls
        );
    }
    eprintln!("DONE,seconds,{}", t.elapsed().as_secs_f64());
    Ok(())
}
