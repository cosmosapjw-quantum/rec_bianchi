use rec_microphysics::rec_integrated::autonomous::*;
fn main() -> Result<()> {
    let a: Vec<_> = std::env::args().collect();
    if a[1] == "start-scan" {
        for v in start_scan(
            a[2].parse().unwrap(),
            a[3].parse().unwrap(),
            a[4].parse().unwrap(),
            a[5].parse().unwrap(),
        )? {
            println!("{:?}", v);
        }
        return Ok(());
    }
    if a[1] == "finite" {
        return run_finite(
            a[2].parse().unwrap(),
            a[3].parse().unwrap(),
            a[4].parse().unwrap(),
            a[5].parse().unwrap(),
            a[6].parse().unwrap(),
            a[7].parse().unwrap(),
            std::io::BufWriter::new(std::io::stdout()),
        );
    }
    if a[1] == "ff" {
        for v in ff_cell_audit(a[2].parse().unwrap())? {
            println!("{:?}", v);
        }
        return Ok(());
    }
    if a[1] == "moving-cell" {
        for v in moving_cell(a[2].parse().unwrap())? {
            println!("{:?}", v);
        }
        return Ok(());
    }
    if a[1] == "local-response" {
        for v in local_response_audit()? {
            println!("{:?}", v);
        }
        return Ok(());
    }
    if a[1] == "reference" {
        for (i, v) in reference_audit()?.iter().enumerate() {
            println!(
                "{},{}",
                i + 1,
                v.iter()
                    .map(|x| format!("{x:.17e}"))
                    .collect::<Vec<_>>()
                    .join(",")
            );
        }
        return Ok(());
    }
    if a[1] == "memory-actual" {
        for v in actual_memory_audit()? {
            println!("{:?}", v);
        }
        return Ok(());
    }
    if a[1] == "memory" {
        println!("{:?}", memory_audit()?);
        return Ok(());
    }
    if a[1] == "continuum" {
        println!("{:?}", continuum_audit()?);
        return Ok(());
    }
    if a[1] == "continuum-run" {
        println!(
            "{:?}",
            continuum_run(a[2].parse().unwrap(), a[3].parse().unwrap())?
        );
        return Ok(());
    }
    run(
        a[1].parse().unwrap(),
        a[2].parse().unwrap(),
        a[3].parse().unwrap(),
        a[4].parse().unwrap(),
        a[5].parse().unwrap(),
        a[6].parse().unwrap(),
        std::io::BufWriter::new(std::io::stdout()),
    )
}
