use rec_microphysics::saha::{Composition,saha_response};
fn main(){
 let c=Composition::rec_reference();
 let calc=|u:f64| {
  let zp=(-u).exp();let n=c.n_h0_m3*zp.powi(3);let t=c.t_cmb_k*zp;
  let r=saha_response(n,t,c.f_he).unwrap();assert!(r.state.xe>0.);
  let dx=-r.dxe_dln_t-3.*r.dxe_dln_n_h;
  ((n*r.state.xe).ln(),-3.+dx/r.state.xe,dx,r.state.xe)
 };
 println!("z_high,z_low,n,integral_logne,exact_logne,error,max_abs_dxe_dlna");
 for (zh,zl) in [(100000_f64,8000_f64),(8000_f64,2000_f64)]{
  let l=-(1.+zh).ln();let r=-(1.+zl).ln();let target=calc(r).0-calc(l).0;
  for n in [32,64,128,256,512,1024,2048]{
   let h=(r-l)/(n as f64);let mut sum=0.;let mut dx=0_f64;
   for i in 0..=n{
    let v=calc(l+(i as f64)*h);let w=if i==0||i==n{1.}else if i%2==0{2.}else{4.};
    sum+=w*v.1;dx=dx.max(v.2.abs());
   }
   let integral=sum*h/3.;
   println!("{zh},{zl},{n},{integral:.17e},{target:.17e},{:.17e},{dx:.17e}",integral-target);
  }
 }
}
