//! Emit analytic Saha responses along the REC early-universe reference clock.
use rec_microphysics::saha::{Composition, saha_response};
fn main() {
    let c = Composition::rec_reference();
    println!(
        "{{\"scope\":\"equilibrium response at fixed n_H,T,fHe partials; no kinetic-history derivative\",\"rows\":["
    );
    for (i, z) in [2000.0, 4000.0, 6000.0, 8000.0, 1e4, 2e4, 1e5]
        .into_iter()
        .enumerate()
    {
        let n = c.n_h0_m3 * (1.0_f64 + z).powi(3);
        let t = c.t_cmb_k * (1.0 + z);
        let r = saha_response(n, t, c.f_he).expect("valid reference");
        if i > 0 {
            println!(",");
        }
        print!(
            "{{\"z\":{z:.17e},\"n_H_m3\":{n:.17e},\"T_K\":{t:.17e},\"xe\":{:.17e},\"dxe_dlnT\":{:.17e},\"dxe_dlnnH\":{:.17e},\"dxe_dfHe\":{:.17e},\"dxe_dlna\":{:.17e}}}",
            r.state.xe,
            r.dxe_dln_t,
            r.dxe_dln_n_h,
            r.dxe_df_he,
            -r.dxe_dln_t - 3.0 * r.dxe_dln_n_h
        );
    }
    println!("]}}");
}
