"""Fixed owner actual C4AT late window; same paid source budgets, new direct knots."""
from pathlib import Path
import numpy as np,math,json,hashlib,time
from scipy.constants import h,k,c,e
from schedule import select
D=Path(__file__).resolve().parent;Y=D.parent/'r118c4at_source_holdout';G=D.parent/'r118c4ao_event_nodes'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 start=time.monotonic();g=np.load(G/'GRAPH_fine.npz');cap=np.load(Y/'CAPTURE.npz');q=np.load(Y/'HOLDOUT.npz')
 m=int(g['inner_count']);x=g['x'][:m];y=g['x'][m:];dx=x[:,None]-y[None,:]
 scale=float(g['scale']);ep=float(g['energy_offset_eV']);ts=q['time_s'];dt=np.r_[0,np.diff(ts)];a=q['activity'][:,m:];Pi=q['Pi'];n0=q['N0']
 T=cap['clock'][:,2];eta=1-cap['clock'][:,1];n=len(ts);assert n==128
 knots=[0,31,63,95,127];paths={j:(D if j in [31,95] else Y)/f'KNOT_{j+1}.npz' for j in knots};C={}
 for j,p in paths.items():
  z=np.load(p);meta=json.loads(p.with_suffix('.json').read_text());assert meta['raw_sha']==sha(p) and meta['capture_sha']==sha(Y/'CAPTURE.npz') and np.array_equal(z['x'],g['x'])
  C[j]=z['C']/eta[j];assert np.all(C[j]>=0)
 def kernel(i,ids):
  l,r=next((l,r) for l,r in zip(ids[:-1],ids[1:]) if l<=i<=r);f=(T[i]-T[l])/(T[r]-T[l]);assert -1e-12<=f<=1+1e-12
  return eta[i]*((1-f)*C[l]+f*C[r])
 # Freeze every selection using actual paid callbacks before offline scoring.
 policies=[];records=[]
 for count in [5,9,17,33]:
  observed=[]
  def get(i):
   assert not observed or i>observed[-1];observed.append(int(i));return a[i].copy()
  idx,v=select(ts,count,get);assert idx.tolist()==observed and np.array_equal(v,a[idx])
  # No hidden data influence: replay callback refuses any index not acquired.
  cached={i:val for i,val in zip(observed,v)}
  idx2,v2=select(ts,count,lambda i:cached[i].copy());assert np.array_equal(idx,idx2) and np.array_equal(v,v2)
  tgrid=ts[0]+np.linspace(0,1,count)*(ts[-1]-ts[0])
  ids=[0]
  for j,t in enumerate(tgrid[1:-1],1):ids.append(int(np.clip(np.argmin(abs(ts-t)),ids[-1]+1,n-count+j)))
  ids.append(n-1)
  lanes={'uniform_index':np.rint(np.linspace(0,n-1,count)).astype(int),'uniform_time':np.array(ids),'causal':idx}
  for label,ix in lanes.items():
   assert len(ix)==count and np.all(np.diff(ix)>0)
   ai=np.array([np.interp(ts,ts[ix],a[ix,k]) for k in range(a.shape[1])]).T
   assert np.all(ai>0)
   policies.append((count,label,ix,ai))
  records.append(dict(count=count,acquired=observed,causal_replay_identical=True))
 (D/'ACQUISITION.json').write_text(json.dumps(dict(scope='causal choice, source snapshots already archived; offline reconstruction after budget',rows=records),indent=2))
 allA=np.stack([a]+[p[3] for p in policies],axis=1);assert allA.shape==(128,13,480)
 out=[];raw={}
 for ids in [[0,63,127],knots]:
  v=np.repeat(n0[:,None],allA.shape[1],axis=1);E=np.zeros(allA.shape[1]);bn=E.copy();bu=E.copy();led=[];invs=[];Ks=[];qs=[]
  for i in range(1,n):
   mat=kernel(i,ids);loss=mat.sum(1)/Pi[i,:m];K=np.sum(mat*dx,axis=1)/Pi[i,:m];qr=np.sum(mat*dx,axis=0)
   inv=1/(1+dt[i]*loss);A=allA[i]
   nxt=(v+dt[i]*(mat@A.T)/scale)*inv[:,None];assert np.all(nxt>0)
   dv=nxt-v;dE=dt[i]*(qr@A.T/scale-K@nxt);E+=dE;bn-=dv.sum(0);bu+=dE-x@dv;v=nxt
   led.append(np.stack([v.sum(0),x@v,bn,bu,E,v.min(0)],axis=1));invs.append(inv);Ks.append(K);qs.append(qr)
  led=np.array(led);nd=float(np.max(abs(led[:,:,0]+led[:,:,2]-n0.sum())));ed=float(np.max(abs(led[:,:,1]+led[:,:,3]-x@n0-led[:,:,4])));assert nd<1e-12 and ed<1e-11
  lam=np.zeros(m);omega=np.zeros_like(a)
  for i in range(n-1,0,-1):
   idx=i-1;lam=-dt[i]*Ks[idx]+(invs[idx+1]*lam if i<n-1 else 0)
   omega[i]=dt[i]*(qs[idx]+(invs[idx]*lam)@kernel(i,ids))/scale
  ref=float(E[0]*ep*scale);rows=[]
  for kpol,(count,label,ix,A) in enumerate(policies,1):
   diff=float((E[kpol]-E[0])*ep*scale);con=np.sum(omega*(A-a),axis=1)*ep*scale;pred=math.fsum(con)
   assert abs(diff-pred)<1e-18,(ids,count,label,diff,pred)
   rows.append(dict(count=count,policy=label,indices=ix.tolist(),error_eV_H=diff,relative_error=abs(diff)/abs(ref),absolute_goal_envelope=math.fsum(abs(con)),adjoint_defect=diff-pred,stock_L1_scaled=float(abs(v[:,kpol]-v[:,0]).sum())))
  tag='kernel'+str(len(ids));raw[tag+'_ledger']=led;raw[tag+'_final']=v;raw[tag+'_omega']=omega
  out.append(dict(kernel_knots=[j+1 for j in ids],reference_eV_H=ref,number_defect=nd,energy_defect=ed,rows=rows))
 baseline=json.loads((Y/'RESULT.json').read_text())['reference_recoil_eV_H'];assert abs(out[0]['reference_eV_H']-baseline)<1e-18
 gaps=[float(np.linalg.norm(kernel(j,[0,63,127])-eta[j]*C[j])/np.linalg.norm(eta[j]*C[j])) for j in [31,95]]
 np.savez_compressed(D/'STUDY.npz',**raw)
 res=dict(scope='fixed late128 actual owner-source capture, cross-only prescribed bath; not kinetic evolution',rows=out,kernel_3to5_relative=abs(out[1]['reference_eV_H']-out[0]['reference_eV_H'])/abs(out[1]['reference_eV_H']),kernel_3to5_eV_H=out[1]['reference_eV_H']-out[0]['reference_eV_H'],direct_kernel_relative_32_96=gaps,prior_capture_sha=sha(Y/'CAPTURE.npz'),knots={str(j+1):sha(p) for j,p in paths.items()},raw_sha=sha(D/'STUDY.npz'),seconds=time.monotonic()-start)
 (D/'RESULT.json').write_text(json.dumps(res,indent=2))
 print(json.dumps(res,indent=2),flush=True)
if __name__=='__main__':main()
