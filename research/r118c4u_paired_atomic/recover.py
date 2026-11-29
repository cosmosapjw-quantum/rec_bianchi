"""Recover the complete saved full trajectory after metadata-only JSON serialization failure."""
from pathlib import Path
import numpy as np,json,hashlib,re
D=Path(__file__).resolve().parent;P=D.parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(a,b):return float(np.linalg.norm(a-b)/max(np.linalg.norm(b),1e-300))
def main():
 a=np.load(D/'PAIRED.npz');b=np.load(D/'PREFIX.npz');r=np.load(P/'r118c4q_full_gas_diffusion/COMPOSED.npz');t=np.load(P/'r118c4t_paired_wide/PAIRED.npz');old=np.load(P/'r118c4t_paired_wide/FULL_FD_0.npz')
 assert len(a['u'])==1774 and all(np.array_equal(a[k],b[k]) for k in a.files) and np.array_equal(a['u'],r['u']) and np.array_equal(a['u'],old['u'])
 assert np.isfinite(a['dy']).all() and np.isfinite(a['last']).all() and np.isfinite(a['last_d']).all()
 log=(D/'PAIRED.log').read_text();m=re.findall(r'^step (\d+) paired .* seconds ([\d.]+)$',log,re.M);assert m[-1][0]=='1773' and 'TypeError: Object of type longdouble is not JSON serializable' in log and log.rstrip().endswith('paired_exit=1')
 d=a['dy']-r['dy'][:,1];p=t['fd']-r['dy'][:,1];out=dict(steps=1773,eps=-2e-5,numerical_seconds=float(m[-1][1]),original_process_exit=1,exit_class='metadata JSON serialization after full final NPZ write',full_array_written=True,checkpoint_array_identity=True,terminal=a['dy'][-1].tolist(),analytic_terminal=r['dy'][-1,1].tolist(),max_gap=np.max(abs(d),axis=0).tolist(),max_gap_index=np.argmax(abs(d),axis=0).tolist(),prior_paired_gap=np.max(abs(p),axis=0).tolist(),baseline_last_relative=rel(a['last'],old['last']),last_tangent_relative=rel(a['last_d'],r['last_d'][1]),limiter_count=len(a['limits']),same_limiter_keys=bool(np.array_equal(a['limits'][:,:3],old['limits'][:,:3]) and np.array_equal(a['limits'][:,:3],r['limits'][:,:3])),missing_full_in_memory=['root_residual','min_positive','per-stage finite checks','active LP diagnostic records'],source_hash={str(p.relative_to(P)):sha(p) for p in [D/'PAIRED.npz',D/'PAIRED.log',P/'r118c4q_full_gas_diffusion/COMPOSED.npz',P/'r118c4t_paired_wide/PAIRED.npz',P/'r118c4t_paired_wide/FULL_FD_0.npz']},scope='full raw results recovered, finite geometry/incident paired solve plus gas-linearization and independent small variables; not exact nonlinear paired gas-rate or live H. Full aggregate metadata lost; short rerun separately.')
 assert out['same_limiter_keys'] and out['baseline_last_relative']<1e-10 and out['last_tangent_relative']<2e-6
 (D/'PAIRED.json').write_text(json.dumps(out,indent=2,allow_nan=False,default=float)+'\n');print(json.dumps(out,indent=2,default=float))
if __name__=='__main__':main()
