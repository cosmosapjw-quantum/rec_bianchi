//! Thin ABI adapter for the exact vendored VigilODE directed and damped moment modules.
#[derive(Debug,thiserror::Error)] pub enum CoreError {
 #[error("{0}")] InvalidInput(String), #[error("{0}")] NonFinite(String)
}
pub type CoreResult<T> = Result<T,CoreError>;
pub mod directed;
pub mod damped_moments;
use directed::Interval;
#[no_mangle] pub extern "C" fn probe_env()->i32{if directed::check_binary64_environment().is_ok(){0}else{1}}
#[no_mangle] pub unsafe extern "C" fn moment(kappa:f64,h:f64,j:usize,k:usize,out:*mut f64)->i32{
 match damped_moments::compute_damped_moment(kappa,h,j,k){Ok(x)=>{*out=x.lo;*out.add(1)=x.hi;0},Err(_)=>1}
}
#[no_mangle] pub unsafe extern "C" fn product_intervals(a0:*const f64,a1:*const f64,b0:*const f64,b1:*const f64,n:usize,lo:*mut f64,hi:*mut f64)->i32{
 for i in 0..n { let v=Interval::new(*a0.add(i),*a1.add(i)).and_then(|a|Interval::new(*b0.add(i),*b1.add(i)).and_then(|b|a.mul(b))); match v{Ok(x)=>{*lo.add(i)=x.lo;*hi.add(i)=x.hi;},Err(_)=>return 1}}
 0
}
#[no_mangle] pub unsafe extern "C" fn affine_step(a:f64,h:f64,y:f64,f0:f64,f1:f64,out:*mut f64)->i32{
 let z=(||->CoreResult<Interval>{let e=directed::exp_interval(-a*h)?;let m0=damped_moments::compute_damped_moment(a,h,0,0)?;let m1=damped_moments::compute_damped_moment(a,h,0,1)?; e.scale(y)?.add(m0.scale(f0)?)?.add(m1.scale((f1-f0)/h)?)})();// unscaled moments: f(s)=f0+(f1-f0)s/h
 match z{Ok(x)=>{*out=x.lo;*out.add(1)=x.hi;0},Err(_)=>1}
}
