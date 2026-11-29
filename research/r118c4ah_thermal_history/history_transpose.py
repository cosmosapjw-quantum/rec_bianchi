"""Transpose the actual fixed-geometry causal event rule on selected full-clock targets.
Coefficient test directions are mathematical probes, not claimed physical histories.
"""
from pathlib import Path
import sys,importlib.util,json,hashlib,time
import numpy as np
from scipy.sparse import coo_matrix,save_npz
from scipy.interpolate import CubicSpline
from numpy.polynomial.legendre import leggauss,legvander
from copy import copy
from types import SimpleNamespace
D=Path(__file__).resolve().parent;P=D.parent;Y=P/'r118c4y_physical_owner'
sys.path.insert(0,str(D));import thermal
spec=importlib.util.spec_from_file_location('coupled',D/'coupled_thermal.py');o=importlib.util.module_from_spec(spec);spec.loader.exec_module(o)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 start=time.monotonic();ctx=o.m0.context(128);z=np.load(Y/'physical_updated.npz');geo=np.load(Y/'PHYSICAL2.npz');he=z['u'];N=len(he)-1
 ctx.v=np.stack([np.interp(he,ctx.he,ctx.v[:,j]) for j in range(ctx.v.shape[1])],axis=1);ctx.he=he
 sh=CubicSpline(he,geo['base_S'],axis=0);c1=copy(ctx);c1.clock=SimpleNamespace(S=lambda u:-.5*ctx.clock.S(u) if u<he[0] else sh(u));m=o.m0.Map(c1,1.)
 rays=np.array([0,ctx.nr//2,ctx.nr-1]);channels=np.array([0,100,136,140,143,179,270,310,312]);sources=np.unique(ctx.src[channels]);srccol=np.searchsorted(sources,ctx.src[channels]);nr=len(rays);nc=len(channels);ns=len(sources)
 targets=np.unique(np.r_[np.arange(1,N+1,37),[2,128,512,886,887,1329,N]]);gl,gw=leggauss(5);rr=[];cc=[];vv=[];events=0;minlag=N;row_unit=5*nr*nc
 def ev(fs,a):return np.stack([fs[k](a[j]) for j,k in enumerate(rays)])
 def delay(u):
  U=np.broadcast_to(u,(nr,nc));return ev(m.g,ev(m.f,U)-m.lr[channels])
 for ti,i in enumerate(targets):
  l,r=he[i-1:i+1];h=r-l;hhist=he[:i];assert np.max(delay(r))<hhist[-1];u=np.full((nr,nc),l)
  for iteration in range(len(hhist)+2):
   active=u<r
   if not active.any():break
   t=delay(u);j=np.searchsorted(hhist,t+2e-14,side='right')-1;before=j<0
   nk=hhist[np.clip(j+1,0,len(hhist)-1)];cross=ev(m.g,ev(m.f,nk)+m.lr[channels]);end=np.minimum(r,np.where(np.isfinite(cross),cross,r));end=np.where(active,end,u);span=end-u
   assert not np.any(active&(span<=0));events+=int(np.count_nonzero(active&(end<r)))
   if i>1:
    k=np.clip(j,0,len(hhist)-2);dt=hhist[k+1]-hhist[k];mask=active&~before;ir,ic=np.nonzero(mask)
    if len(ir):assert np.max(k[mask])<=i-2;minlag=min(minlag,int(np.min(i-1-k[mask])))
    for q,w in zip(gl,gw):
     x=u+(q+1)*span/2;s=2*np.clip((delay(x)-hhist[k])/dt,0,1)-1;V=legvander(s,6);tau=(x-l)/h;wt=w*span/(2*h)
     for order in range(5):
      rows=ti*row_unit+order*nr*nc+ir*nc+ic
      cols=k[mask,None]*(nr*ns*7)+ir[:,None]*(ns*7)+srccol[ic,None]*7+np.arange(7)
      vals=(wt*tau**order)[mask,None]*V[mask]
      rr.extend(np.repeat(rows,7));cc.extend(cols.ravel());vv.extend(vals.ravel())
   u=end
  else:raise ValueError('event progress limit')
 H=coo_matrix((vv,(rr,cc)),shape=(len(targets)*row_unit,N*nr*ns*7)).tocsr();H.sum_duplicates();H.eliminate_zeros()
 rng=np.random.default_rng(1184030);direction=rng.normal(size=(N,nr,ns,7));base=np.zeros((N,ctx.nr,314,7));base[:,rays[:,None],sources[None,:],:]=direction
 actual=[]
 for i in targets:actual.append(m.mom3(int(i),*he[i-1:i+1],base)[:,rays[:,None],channels[None,:]])
 actual=np.array(actual).ravel();compiled=H@direction.ravel();forward_gross=float(np.linalg.norm(actual-compiled)/max(np.linalg.norm(actual),1e-300));assert forward_gross<1e-11
 dual=rng.normal(size=H.shape[0]);grad=H.T@dual;left=float(dual@actual);right=float(grad@direction.ravel());gross=float(np.sum(abs(dual*actual))+np.sum(abs(grad*direction.ravel())));dot_defect=abs(left-right)/max(gross,1e-300);assert dot_defect<1e-11
 # Constant Legendre coefficient exposes normalization and initial zero history.
 const=np.zeros_like(direction);const[...,0]=1;response=(H@const.ravel()).reshape(len(targets),5,nr,nc);assert np.max(abs(response[targets==1]))==0
 # Single coefficient impulse checks the signed high-order map and strict causal support.
 nzcol=int(H.indices[len(H.indices)//2]);imp=np.zeros(H.shape[1]);imp[nzcol]=1;ires=H@imp;cells=targets[np.unique(np.flatnonzero(ires)//row_unit)];source_cell=nzcol//(nr*ns*7);assert np.all(cells>=source_cell+2)
 # Original forward finite differences on three actual late targets with a nonzero baseline.
 checks=[];A0=base.copy();A0*=.37;d0=direction.copy();d0=np.cos(d0);delta=np.zeros_like(base);delta[:,rays[:,None],sources[None,:],:]=d0
 for i in [128,887,N]:
  ti=int(np.searchsorted(targets,i));pred=(H@d0.ravel())[ti*row_unit:(ti+1)*row_unit]
  for eps in [1e-4,1e-6]:
   ap=m.mom3(i,*he[i-1:i+1],A0+eps*delta)[:,rays[:,None],channels[None,:]].ravel();am=m.mom3(i,*he[i-1:i+1],A0-eps*delta)[:,rays[:,None],channels[None,:]].ravel();fd=(ap-am)/(2*eps);err=float(np.linalg.norm(fd-pred)/max(np.linalg.norm(pred),1e-300));assert err<1e-8;checks.append(dict(step=i,epsilon=eps,relative=err))
 save_npz(D/'HISTORY_OPERATOR.npz',H);np.savez_compressed(D/'HISTORY_ADJOINT.npz',targets=targets,rays=rays,channels=channels,sources=sources,direction=direction,dual=dual,gradient=grad.reshape(direction.shape),forward=actual.reshape(len(targets),5,nr,nc),constant_response=response,impulse=ires,impulse_column=np.array(nzcol))
 res=dict(status='COMPLETE',targets=len(targets),clock_cells=N,rays=rays.tolist(),channels=channels.tolist(),source_channels=sources.tolist(),operator_shape=list(H.shape),nonzeros=H.nnz,selected_event_splits=events,min_history_cell_lag=minlag,forward_original_relative=forward_gross,adjoint_dot_gross=dot_defect,dot_left=left,dot_right=right,finite_difference=checks,seconds=time.monotonic()-start,seed=1184030,geometry_sha=sha(Y/'PHYSICAL2.npz'),clock_sha=sha(Y/'physical_updated.npz'),original_forward_sha=sha(P/'r118c3z_refined_retarded/quadratic_generated.py'),code_sha=sha(Path(__file__)),operator_sha=sha(D/'HISTORY_OPERATOR.npz'),evidence_sha=sha(D/'HISTORY_ADJOINT.npz'),scope='actual fixed-geometry finite retarded-history linear operator on stated target cells/rays/channels, all7 source coefficients; excludes moving-geometry, nonlinear gas root, active limiter and observer composition')
 (D/'HISTORY_ADJOINT.json').write_text(json.dumps(res,indent=2)+'\n');print(json.dumps(res,indent=2),flush=True)
if __name__=='__main__':main()
