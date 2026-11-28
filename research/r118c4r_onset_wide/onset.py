"""Counterfactual source-owned one-cell onset response, exact overlap GL5 check."""
from pathlib import Path
import sys,json,numpy as np,hashlib
from scipy.optimize import brentq
from numpy.polynomial.legendre import leggauss,legval
from prefix import context,Map,p,JumpResponse,L,mass
D=Path(__file__).resolve().parent;P=D.parent/'r118c4q_full_gas_diffusion'
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def main():
 c=context(128);ref=P.parent/'r118c4h_goal_adjoint/goal_q3_128_-0.5.npz';z=np.load(ref);he=z['he'];c.v=np.stack([np.interp(he,c.he,c.v[:,j]) for j in range(c.v.shape[1])],axis=1);c.he=he;nr=c.nr
 tangent=np.load(P/'COMPOSED.npz');base=np.load(D/'SMALL_FD_0.npz');gl,gw=leggauss(5);rays=[9,11,21,23];channel=131;mask=np.zeros((nr,313),bool);mask[rays,channel]=True
 def load(p0):
  s=np.load(D/f'LOCAL_{p0:+g}_1.npz');A=np.zeros((128,nr,314,7));A[0]=s['co'];return A
 def onset(m,A,i):
  l,r=he[i-1:i+1];h=r-l;U=m.mom3(i,l,r,A)*mask[None,:,:];X=np.zeros_like(U);out=[]
  c0=m.ev(m.g,m.ev(m.f,np.full((nr,313),he[0]))+m.lr);c1=m.ev(m.g,m.ev(m.f,np.full((nr,313),he[1]))+m.lr)
  for ray in rays:
   b=max(l,c0[ray,channel]);e=min(r,c1[ray,channel]);length=max(0,e-b);coef=A[0,ray,c.src[channel]]
   if length>0:
    for zz,wt in zip(gl,gw):
     u=b+(zz+1)*length/2;t=m.t(u)[ray,channel];v=legval(2*np.clip((t-he[0])/(he[1]-he[0]),0,1)-1,coef);X[:,ray,channel]+=wt*length/(2*h)*v*((u-l)/h)**np.arange(5)
   out.append(dict(ray=ray,arrival_minus_right=float(c0[ray,channel]-r),overlap_fraction=float(length/h),first_value=float(legval(-1,coef))))
  return U,X,out
 def solve(m,i,y0,U,nom):
  l,r=he[i-1:i+1];h=r-l;mid=(l+r)/2;w=np.einsum('kjm,mrc->kjrc',L,U);ang=[m.state(u) for u in [l,mid,r]]
  def gas(u,y,j):
   s,_,_=c.snap(u,y[0],y[1]*3000,c.zero);a,ww=ang[j];rr,_,_=p.step(s,a,np.zeros((nr,313)),ww);jr=JumpResponse(s,a,ww);_,_,gg=jr.apply(w[0,j]);return float(mass[0,j]*rr.dxHII_dln_a+gg)
  f0=gas(l,y0,0);H=np.interp(mid,c.ge,c.g['h'])*2.1842852410855023e-18;Tr=c.model.tcmb0_K*np.exp(-mid)/3000;sc=p.COMPTON_GAMMA_PER_T4_S_INV_K4*(Tr*3000)**4/H
  def trial(dx):
   xmid=y0[0]+dx/2;T0=y0[1];B=sc*xmid/(1+xmid+c.model.f_he);T=T0+h*(B*(Tr-T0)-2*T0)/(1+h*(2+B)/2);y=np.array([y0[0]+dx,T]);return dx-h*(f0+gas(mid,(y0+y)/2,1)+gas(r,y,2))
  width=max(1e-4,4*abs(nom-y0[0]));return brentq(trial,max(-width,-.99*y0[0]),min(width,.99*(1-y0[0])),xtol=1e-19,rtol=1e-14)
 m0=Map(c,-.5);A0=load(0.);u0={i:onset(m0,A0,i) for i in [99,100]}
 rows=[];arrays={}
 for p0 in [-1e-5,-2e-5,-2.7e-5,-2.9e-5,-4e-5,-6e-5,2e-5]:
  m=Map(c,-.5+p0);A=load(p0);path=D/f'SMALL_FD_{p0:g}.npz';a=np.load(path);j=0 if p0>0 else 1;eps=abs(p0);FD=(a['y']-base['y'])/eps;res=FD-tangent['dy'][:129,j]
  for i in [99,100]:
   local=np.load(D/f'LOCAL_{p0:+g}_{i}.npz');U=local['U'];F,X,arr=onset(m,A,i);change=F-u0[i][0]
   # Counterfactual replaces only the selected first-cell incoming moments with nominal values.
   dx=solve(m,i,a['y'][i-1],U,a['y'][i,0]);dx0=solve(m,i,a['y'][i-1],U-change,a['y'][i,0])
   pred=(dx-dx0)/eps;actual=float(res[i,0]);increment_gap=float(res[i,0]-res[i-1,0]);rg=float(abs(a['y'][i-1,0]+dx-a['y'][i,0]))
   row=dict(p=p0,step=i,arrivals=arr,onset_norm=float(np.linalg.norm(F)),overlap_gl5_absolute=float(np.linalg.norm(F-X)),overlap_gl5_relative=float(np.linalg.norm(F-X)/max(np.linalg.norm(F),1e-300)),counterfactual_dx_per_abs_p=float(pred),trajectory_gap=actual,increment_gap=increment_gap,replayed_endpoint_gap=rg,residual_after_local_replacement=float(increment_gap-pred))
   assert rg<1e-14
   rows.append(row);arrays[f'{p0:+g}_{i}_actual']=F;arrays[f'{p0:+g}_{i}_direct']=X;arrays[f'{p0:+g}_{i}_change']=change
   print(json.dumps(row),flush=True)
 np.savez_compressed(D/'ONSET.npz',**arrays)
 (D/'ONSET.json').write_text(json.dumps(dict(rows=rows,prior_sha=sha(P/'COMPOSED.npz'),baseline_sha=sha(ref),scope='source-owned one-cell counterfactual replacing only four onset channels first-cell incoming contribution; same nonlinear source solver; local diagnostic not full trajectory repair'),indent=2,allow_nan=False)+'\n')
if __name__=='__main__':main()
