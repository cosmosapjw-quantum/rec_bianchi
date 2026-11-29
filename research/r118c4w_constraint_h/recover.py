from pathlib import Path
import json,numpy as np,hashlib,re,shutil
D=Path(__file__).resolve().parent;P=D.parent;R=D/'constraint'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(x,y):return float(np.linalg.norm(x-y)/max(np.linalg.norm(y),1e-300))
def main():
 a=np.load(R/'PREFIX.npz');ref=np.load(P/'r118c4q_full_gas_diffusion/COMPOSED.npz');old=np.load(P/'r118c4v_finite_pair/full/PAIRED.npz');b=np.load(P/'r118c4t_paired_wide/FULL_FD_0.npz');rows=[json.loads(l) for l in (R/'STEPS.jsonl').read_text().splitlines()]
 assert [x['step'] for x in rows]==list(range(1,1774)) and np.array_equal(a['u'],ref['u']) and np.array_equal(a['dy'][1:],np.array([x['state'] for x in rows]))
 assert np.array_equal(a['limits'][:,:3],ref['limits'][:,:3]) and sum(x['limiter_count'] for x in rows)==len(a['limits'])==10
 log=(D/'CONSTRAINT.log').read_text();m=re.findall(r'^step (\d+) paired .* seconds ([\d.]+)$',log,re.M);assert m[-1][0]=='1773' and 'bad operand type for abs()' in log
 o=dict(steps=1773,mode='constraint',original_exit=1,exit_class='metadata only abs(list), after full PREFIX and incremental step diagnostics saved',seconds=float(m[-1][1]),max_Hfrac=float(np.max(np.abs(a['Hfrac']))),max_Hgas=float(np.max(np.abs(a['Hgas']))),terminal=a['dy'][-1].tolist(),fixed_terminal=old['dy'][-1].tolist(),fixed_difference_max=np.max(abs(a['dy']-old['dy']),axis=0).tolist(),root_residual=max(abs(x['root']) for x in rows),min_positive=min(x['min_positive'] for x in rows),limiter_count=len(a['limits']),same_limiter_keys=True,baseline_last_relative=rel(a['last'],b['last']),last_tangent_relative_vs_fixed=rel(a['last_d'],old['last_d']),H_decomposition_abs=float(np.max(abs(a['Hfrac']-a['Hshear']-a['Hgas']))),source_sha=sha(R/'PREFIX.npz'),scope='full fixed accepted clock relative Hamiltonian closure, linearized limiter; recovered aggregate from complete step data, no lost root/min/keys, per-cell detailed active records not recovered')
 assert o['root_residual']<1e-20 and o['min_positive']>0
 shutil.copyfile(R/'PREFIX.npz',R/'PAIRED.npz');(R/'PAIRED.json').write_text(json.dumps(o,indent=2,allow_nan=False)+'\n');print(json.dumps(o,indent=2))
if __name__=='__main__':main()
