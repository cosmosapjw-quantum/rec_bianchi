"""Same-runner full weak-history signed secant audit against C4Q analytic tangent."""
from pathlib import Path
import numpy as np,json,hashlib
D=Path(__file__).resolve().parent;P=D.parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 a=D/'FULL_FD_-2e-05.npz';b=D/'FULL_FD_0.npz';o=P/'r118c4q_full_gas_diffusion/COMPOSED.npz';x=np.load(a);z=np.load(b);r=np.load(o);assert len(x['u'])==1774 and np.array_equal(x['u'],z['u']) and np.array_equal(z['u'],r['u'])
 ep=2e-5;fd=(x['y']-z['y'])/ep;err=fd-r['dy'][:,1];last=(x['last']-z['last'])/ep;dlast=r['last_d'][1];limits=bool(np.array_equal(x['limits'][:,:3],z['limits'][:,:3]) and np.array_equal(z['limits'][:,:3],r['limits'][:,:3]))
 old=np.load(P/'r118c4k_lambda_tangent/FD_-0.003.npz');oldfd=(old['y']-r['y'])/.003;olderr=oldfd-r['dy'][:,1];oldlast=(old['last']-r['last'])/.003
 out=dict(steps=1773,eps=-ep,source_sha={p.name:sha(p) for p in [a,b,o]},baseline_max_abs=np.max(abs(z['y']-r['y']),axis=0).tolist(),max_gap=np.max(abs(err),axis=0).tolist(),max_gap_step=np.argmax(abs(err),axis=0).tolist(),old_max_gap=np.max(abs(olderr),axis=0).tolist(),step99_gap=err[99].tolist(),step100_gap=err[100].tolist(),terminal_fd=fd[-1].tolist(),terminal_analytic=r['dy'][-1,1].tolist(),terminal_error=err[-1].tolist(),final_history_relative=float(np.linalg.norm(last-dlast)/np.linalg.norm(dlast)),old_history_relative=float(np.linalg.norm(oldlast-dlast)/np.linalg.norm(dlast)),same_limiter_keys=limits,minus_limiter_count=len(x['limits']),thermal_nonzero_nodes=int(np.count_nonzero(fd[:,1])),thermal_peak_analytic=float(np.max(abs(r['dy'][:,1,1]))),scope='actual full 1773-step same-runner minus and zero native nonlinear histories, no step99 onset crossing at selected amplitude, subtraction floor at tiny temperature signal; not live H or full analytic certification')
 assert limits and len(x['limits'])==10 and out['final_history_relative']<2e-6
 np.savez_compressed(D/'SIGNED.npz',u=x['u'],fd=fd,error=err,old_error=olderr,last_fd=last,last_analytic=dlast)
 (D/'SIGNED.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n');print(json.dumps(out,indent=2))
if __name__=='__main__':main()
