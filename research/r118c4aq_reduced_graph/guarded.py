"""Actual low-cost per-bin endpoint activity guard, no full-node hot-loop reconstruction."""
from pathlib import Path
import numpy as np,math,json,time,hashlib
D=Path(__file__).resolve().parent;P=D.parent/'r118c4ao_event_nodes';Q=D.parent/'r118c4ap_adaptive_moments'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(L,n,steps,T,guard=None):
 v=n.copy();dt=T/steps;minimum=float(v.min())
 for _ in range(steps):
  v=v+dt*(L@v);a=float(v.min());assert a>=0
  if guard is not None:
   z=v.reshape(-1,2)
   a=min(a,float(np.min(np.sum(guard[:,0,:]*z,axis=1))),float(np.min(np.sum(guard[:,1,:]*z,axis=1))))
   assert a>=0
  minimum=min(minimum,a)
 return v,minimum
def main():
 q=np.load(P/'GRAPH_fine.npz');v=np.load(D/'REDUCED.npz');meta=json.loads((D/'RESULT.json').read_text());parts=json.loads((Q/'PARTITIONS.json').read_text());x=q['x'];scale=float(q['scale']);p=q['Pi']/scale;C=q['C']/scale;m=int(q['inner_count']);n=q['N0']/scale;N=len(x)
 LF=np.zeros((N,N));LF[:m,m:]=C;LF[m:,:m]=C.T;np.fill_diagonal(LF,-LF.sum(1));LF/=p[None,:];T=meta['T_seconds'];rows=[];out={}
 for name,r in meta['records'].items():
  g=[np.array(a) for a in parts[name]['groups']];H=v[name+'_H'];A=v[name+'_affine_lift'];L=v[name+'_LA'];X=v[name+'_X'];y=H.T@n
  guard=np.array([A[j[[0,-1]],2*i:2*i+2] for i,j in enumerate(g)])
  # positivity of linear activity at endpoints iff all node activities nonnegative.
  for label,z in [('initial',n),('holdout',q['N32']/scale)]:
   yy=H.T@z;full=A@yy;ends=np.einsum('gij,gj->gi',guard,yy.reshape(-1,2));assert np.all(ends>=0)==np.all(full>=0)
   # demonstrate general-domain counterexample, if any: unit endpoint coordinate gives signed lift.
  neg=int(np.count_nonzero(A<0));assert neg>0
  z,mi=run(L,y,64,T,guard);full,mf=run(LF,n,64,T)
  assert np.array_equal(z,v[name+'_affine_64']) and np.max(abs(full-v['full_64']))<1e-14
  ts=[[],[]]
  for k in range(20):
   for i in [k%2,1-k%2]:
    L0,y0,gd=[(LF,n,None),(L,y,guard)][i];t=time.perf_counter();run(L0,y0,64,T,gd);ts[i].append(time.perf_counter()-t)
  med=[float(np.median(t)) for t in ts];goal=abs(X@z-x@full)*float(q['energy_offset_eV'])*scale
  rr=r['dynamics']['affine'][-1];assert abs(goal-rr['energy_error_eV_H'])<1e-20
  rows.append(dict(name=name,reduced_nodes=len(y),full_median_s=med[0],guarded_reduced_median_s=med[1],speedup=med[0]/med[1],setup_s=r['setup_s'],break_even_runs_at_measured_setup=float(r['setup_s']/max(med[0]-med[1],1e-300)),energy_error_eV_H=goal,relative_to_full_matter=goal/abs(rr['ref_matter_energy_eV_H']),negative_lift_coefficients=neg,guard_min_stock=mi,full_times=ts[0],reduced_times=ts[1]))
  out[name+'_guard']=guard
 np.savez_compressed(D/'GUARDS.npz',**out);(D/'GUARDED.json').write_text(json.dumps(dict(scope='actual 64-step single-thread interleaved full vs affine reduced loop with exact local positivity guard; includes positivity check but excludes setup and end reconstruction; guard refuses infeasible state, no automatic correction',source_sha=sha(D/'REDUCED.npz'),raw_sha=sha(D/'GUARDS.npz'),rows=rows),indent=2)+'\n');print(rows,flush=True)
if __name__=='__main__':main()
