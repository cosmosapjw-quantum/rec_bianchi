"""Actual C4BC coupled owner: initial interval refinement and stationary-stock diagnostic.
Canonical table/domain and source ownership unchanged. Stationary stock is a counterfactual,
not a replacement IC or reconstructed prehistory."""
import os,sys,math,json,time,hashlib,argparse
from pathlib import Path
import numpy as np
from scipy.constants import h,k,e
from scipy.linalg import lu_factor,lu_solve
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'r118c4bc_hot_capture'))
from hot import HotProblem
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def put(p,v):Path(p).write_text(json.dumps(v,indent=2,allow_nan=False)+'\n')
def split_clock(u,n):
 assert n>=1 and np.all(np.diff(u)>0)
 return np.r_[np.linspace(u[0],u[1],n+1),u[2:]]
def residual_metrics(rhs,co,ad,at):
 res=rhs-co-ad-at
 return dict(max_rel=float(np.max(abs(res))/max(np.max(abs(rhs)),np.max(abs(co))+np.max(abs(ad))+np.max(abs(at)),1e-300)),sum_abs=float(abs(math.fsum(res))))
def bind(p,n):
 old=p.he.copy();gas=p.gas.copy();he=split_clock(old,n)
 p.he=he;p.m.c.he=he;p.ctx.he=he
 p.gas=np.stack([np.interp(he,old,gas[:,j]) for j in range(gas.shape[1])],axis=1)
 assert he[n]==old[1]
 return old
def frozen_stationary(p,x,theta,A):
 # Exact first-interval frozen-gas operator. Average the actual stage and incoming moments;
 # time-dependent external geometry and no inherited departure history as in native step.
 i=1;l,r=p.he[:2];mid=(l+r)/2;dt=r-l;T=3000*theta
 J=np.einsum('kjm,mrc->kjrc',p.m0.L,p.moments(i,A));blue,binfo=p.live_blue(i,A,T)
 F0=np.zeros(9);F1=np.zeros((9,9))
 blocks=[]
 for j,u in enumerate([l,mid,r]):
  a,b,end,fac=p.owner(u,x,T,J[:,j],p.m0.mass[:,j]);F0+=a;F1+=b;blocks.append((end,fac))
 C,E,pi,gg,pref,ar,rate,d,phase,bfac=p.live_fields(mid,x,T,0.);P=p.z.hats(p.x,(p.freq-p.nu0)/d);V=P.T/(phase*gg*p.FS)[None,:];bl=bfac*blue
 L=C/pi[None,:];np.fill_diagonal(L,-L.sum(0));L[np.arange(len(p.x)-1),np.arange(1,len(p.x))]+=rate[1:];L[np.arange(len(p.x)),np.arange(len(p.x))]-=rate
 Aatom=P@F1@V/p.scale;L+=Aatom
 s0=(C*(ar[None,:]-ar[:,None])).sum(1)+P@F0/p.scale;s0[-1]+=bl
 M=-L.copy();ix=int(np.argmax(pi));M[ix]=-Aatom.sum(0);M[ix,0]+=rate[0]
 rhs=s0.copy();rhs[ix]=math.fsum(F0)/p.scale+bl
 sc=np.maximum(np.max(abs(M),axis=1),1e-300);lu=lu_factor(M/sc[:,None],check_finite=False);y=lu_solve(lu,rhs/sc,check_finite=False)
 def flux(y):
  f=V@y;F=F0+F1@f;ac=ar+y/pi;Fij=C*(ac[None,:]-ac[:,None]);co=Fij.sum(1)
  ad=-rate*y;ad[:-1]+=rate[1:]*y[1:];ad[-1]+=bl;at=P@F/p.scale
  return f,F,co,ad,at,Fij
 for _ in range(3):
  f,F,co,ad,at,Fij=flux(y);rr=co+ad+at;rr[ix]=math.fsum(at)+bl-rate[0]*y[0];y+=lu_solve(lu,rr/sc,check_finite=False)
 f,F,co,ad,at,Fij=flux(y);rr=co+ad+at
 gross=max(float(np.max(abs(co))+np.max(abs(ad))+np.max(abs(at))),1e-300)
 energy_gross=float(np.sum(abs(p.x*co))+np.sum(abs(p.x*ad))+np.sum(abs(p.x*at)))
 minstock=float(np.min(pref+y))
 gas=0.;kin=0.
 for j,(end,fac) in enumerate(blocks):
  _,gf,_,_,rv,*_=end(f);gas+=gf
  z,_=p.z.stage_kinetic(p.ctx.model.table,fac[0],p.m0.mass[0,j],rv);kin+=z
 diag=dict(scope='stationary frozen first-interval continuum with fixed gas and zero inherited history; conditional IC only',max_rel=float(np.max(abs(rr))/gross),number_rel=float(abs(math.fsum(rr))/max(np.sum(abs(co))+np.sum(abs(ad))+np.sum(abs(at)),1e-300)),energy_rel=float(abs(np.dot(p.x,rr))/max(energy_gross,1e-300)),min_stock=minstock,initial_photons_per_H=float(math.fsum(pref)*p.scale),departure_photons_per_H=float(math.fsum(y)*p.scale),gas_dxdu=float(gas),kinetic_eV_H_per_du=float(kin),recoil_eV_H_per_du=float(.5*np.sum((p.x[:,None]-p.x[None,:])*Fij)*h*d/e*p.scale),blue=binfo)
 if not np.isfinite(y).all() or minstock<=0 or diag['max_rel']>1e-8 or diag['number_rel']>1e-8 or diag['energy_rel']>1e-8:
  return None,diag
 return y,diag
def run(n,mode,prepared):
 t0=time.monotonic();p=HotProblem(None,True);old=bind(p,n);A=np.zeros((n,p.nr,314,7));xp=float(p.hist['gas_x'][0]);tp=float(p.hist['gas_T'][0])/3000;yp=p.hist['dy'][0].copy()
 label=f'{mode}_{n}'+('_prepared' if prepared else '')
 diag=None
 if prepared:
  y,diag=frozen_stationary(p,xp,tp,A);print(label,'stationary',diag,flush=True)
  if y is None:
   result=dict(label=label,mode=mode,prepared=prepared,requested=n,steps=0,status='STATIONARY_REFUSED',stationary=diag,rows=[],archive_sha=sha(p.archive),graph_paths=p.graph_paths,seconds=time.monotonic()-t0)
   put(D/f'{label}.json',result);return
  yp=y
 xs=[xp];ts=[tp];ys=[yp.copy()];rows=[];fail=None
 for i in range(1,n+1):
  v,fail=p.trial(i,xp,tp,yp,A,mode)
  if v is None:
   print(label,'REFUSED',i,fail['reason'],flush=True);break
  z=v['z'];th=z['thermal'];xn,tn=v['x'],v['theta']
  assert z['minimum']>0 and abs(z['res'])<1e-13
  assert abs(th['identity_defect'])<1e-13 and z['number_ledger']<1e-5 and z['energy_ledger']<1e-5
  tr=p.Tr0*np.exp(-p.he[i]);assert 3000*tn<=tr+1e-8
  A[i-1]=v['co'];yp=z['y'];xp=xn;tp=tn
  xs.append(xp);ts.append(tp);ys.append(yp.copy())
  rows.append(dict(i=i,u=float(p.he[i]),x=xn,T_K=tn*3000,Tr_K=float(tr),gas_dx=float(xn-xs[-2]),T_gap_K=float(tr-tn*3000),thermal=th,kinetic=z['kinetic'],min_stock=z['minimum'],number_ledger=z['number_ledger'],energy_ledger=z['energy_ledger'],calls=v['calls'],limits=len(v['limits'])))
  print(label,'ROOT',i,xn,tn*3000,th['energy'],flush=True)
 raw=D/f'{label}.npz';np.savez_compressed(raw,u=p.he[:len(rows)+1],x=np.array(xs),T_K=3000*np.array(ts),dy=np.array(ys),history=A[:len(rows)])
 result=dict(label=label,mode=mode,prepared=prepared,requested=n,steps=len(rows),status='COMPLETE' if len(rows)==n else 'REFUSED',stationary=diag,rows=rows,refusal=fail,raw_sha=sha(raw),original_interval=old[:2].tolist(),archive_sha=sha(p.archive),graph_paths=p.graph_paths,seconds=time.monotonic()-t0)
 put(D/f'{label}.json',result)
 print('DONE',label,result['status'],result['steps'],flush=True)
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('n',type=int);ap.add_argument('mode',choices=['capture','capacity']);ap.add_argument('--prepared',action='store_true');a=ap.parse_args();run(a.n,a.mode,a.prepared)
