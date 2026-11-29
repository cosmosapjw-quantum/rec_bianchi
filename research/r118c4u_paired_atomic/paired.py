"""Paired fixed-gas finite angular/incident atomic solve with separately represented gas deltas.
A1 dz = db - dA z0, not subtraction of two gas rates.
"""
from pathlib import Path
import sys,json,hashlib,time
import numpy as np
from scipy.linalg import solve_banded
from numpy.polynomial.legendre import leggauss
D=Path(__file__).resolve().parent;P=D.parent
sys.path[:0]=[str(P/'r118c4t_paired_wide'),str(P/'r118c4n_exact_spline_atomic'),str(P/'r118c4q_full_gas_diffusion'),str(P/'r118c4m_analytic_history')]
from full import context,p,Map,L,C,mass,reconstruct,JumpResponse
from atomic_x import jvp as xjvp
from thermal import jvp as tjvp
from limiter import analytic
from full_bianchi_hyrec.trajectory.full_2012_atomic_source import _original_escape_factors,accurate_escape_factors
from full_bianchi_hyrec.trajectory.hmla_flrw import LYA_FACT_CM3
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def rel(x,y):return float(np.linalg.norm(x-y)/max(np.linalg.norm(y),1e-300))
def invsolver(s,vv):
 ab=np.zeros_like(s.Tvv);ab[1]=vv;ab[0,1:]=s.Tvv[2,:-1];ab[2,:-1]=s.Tvv[1,1:]
 Z=solve_banded((1,1),ab,s.Tvr.T,check_finite=False);E=s.Trr-s.Trv@Z
 def solve(b,r):
  v=solve_banded((1,1),ab,b,check_finite=False);rr=np.linalg.solve(E,r-s.Trv@v);return rr,v-Z@rr
 return solve
def escape_der(t):
 q=np.asarray(t);p=np.empty_like(q);small=q<.03;z=q[small];p[small]=.5+z*(-1/3+z*(1/8+z*(-1/30+z*(1/144-z/840))));z=q[~small];p[~small]=(-np.expm1(-z)-z*np.exp(-z))/z**2;return p
def pair(s,a0,w0,a1,w1,I,dI,ms):
 # All three weak moments solved at once. I and dI have shape (3,nray,313).
 w0=w0/w0.sum();w1=w1/w1.sum();dw=w1-w0;D0=s.Dtau[None,:]/a0[:,None];dD=-D0*(a1-a0)[:,None]/a1[:,None];D1=D0+dD
 pi0,tr0=accurate_escape_factors(D0);pi1,tr1=accurate_escape_factors(D1)
 # Four-point GL integration of exact escape derivative, stable in small finite differences.
 z,w=leggauss(4);dpi=dD*sum(wt/2*escape_der(D0+(t+1)/2*dD) for t,wt in zip(z,w));dtr=-np.exp(-D0)*np.expm1(-dD)
 g0,_=_original_escape_factors(s.Dtau);gamma=g0*s.Tvv[0];ok=gamma>0
 inv0=np.divide(pi0,gamma[None,:],out=np.broadcast_to(1/(a0[:,None]*s.Tvv[0]),pi0.shape).copy(),where=ok)
 dinv=np.divide(dpi,gamma[None,:],out=-inv0*(a1-a0)[:,None]/a1[:,None],where=ok)
 Dn0=w0@inv0;dDn=dw@inv0+w1@dinv;vv0=1/Dn0;vv1=1/(Dn0+dDn);dvv=-dDn*vv0*vv1
 J0=np.einsum('i,ij,kij->kj',w0,1-pi0,I[:,:,:311]);dJ=np.einsum('i,ij,kij->kj',dw,1-pi0,I[:,:,:311])+np.einsum('i,ij,kij->kj',w1,1-pi1,dI[:,:,:311])-np.einsum('i,ij,kij->kj',w1,dpi,I[:,:,:311]);x1=1-s.xHII;bv0=x1*vv0[None,:]*J0;dbv=x1*(dvv[None,:]*J0+vv1[None,:]*dJ)
 Lya=LYA_FACT_CM3*s.H_s_inv/(s.nH_cgs*x1);k=np.array([1.664786871919931,1.]);ly0=np.einsum('i,i,kij->kj',w0,a0,I[:,:,311:]);dly=np.einsum('i,kij->kj',dw*a0+w1*(a1-a0),I[:,:,311:])+np.einsum('i,i,kij->kj',w1,a1,dI[:,:,311:]);br0=ms[:,None]*s.sr[None,:]+3*Lya*x1*ly0[:,::-1]*k;dbr=3*Lya*x1*dly[:,::-1]*k
 r0,v0=invsolver(s,vv0)(bv0.T,br0.T);dr,dv=invsolver(s,vv1)(dbv.T-dvv[:,None]*v0,dbr.T)
 def eq(r,v):
  nb=np.zeros_like(v);nb[1:]+=v[:-1]*s.Tvv[1,1:,None];nb[:-1]+=v[1:]*s.Tvv[2,:-1,None];return np.divide(-(s.Tvr.T@r+nb),x1*gamma[:,None],out=np.zeros_like(v),where=ok[:,None]).T
 q0=eq(r0,v0);dq=eq(dr,dv);o0=I[:,:,:311]+(q0[:,None,:]-I[:,:,:311])*tr0[None,:,:];do=dI[:,:,:311]+(dq[:,None,:]-dI[:,:,:311])*tr1[None,:,:]+(q0[:,None,:]-I[:,:,:311])*dtr[None,:,:];mask=s.Dtau<=1e-30;o0[:,:,mask]=I[:,:,:311][:,:,mask];do[:,:,mask]=dI[:,:,:311][:,:,mask]
 def ly(r):return np.broadcast_to(np.stack([r[1]/(3*x1),r[0]/x1*np.exp(-1.8886508433247664/s.Tr_eV),r[0]/x1*np.exp(-2.5496786384884356/s.Tr_eV)],axis=1)[:,None,:],(3,len(a0),3))
 sr=np.sum(s.nH_cgs*(s.saha_ratio*x1*s.DAlpha_cgs+s.Alpha_cgs*(s.xe*s.xHII-s.saha_ratio*x1)))
 F0=(s.Beta_s_inv@r0-ms*sr)/s.H_s_inv;dF=s.Beta_s_inv@dr/s.H_s_inv
 return float(F0[0]),np.concatenate([o0,ly(r0)],axis=2),float(dF[0]),np.concatenate([do,ly(dr)],axis=2)
def main(N=1773):
 c=context(128);ref=P/'r118c4h_goal_adjoint/goal_q3_128_-0.5.npz';q=np.load(ref);he=q['he'];c.v=np.stack([np.interp(he,c.he,c.v[:,j]) for j in range(c.v.shape[1])],axis=1);c.he=he;old=np.load(P/'r118c4t_paired_wide/FULL_FD_0.npz');tar=np.load(P/'r118c4q_full_gas_diffusion/COMPOSED.npz');v=old['y'];nr=c.nr;ep=2e-5;M0=Map(c,-.5);M1=Map(c,-.5-ep);gl,gw=leggauss(5);A=np.zeros((N,nr,314,7));DA=np.zeros_like(A);y=np.zeros(2);ys=[y.copy()];lims=[];act=[];checks=[];maxres=0.;mipos=1e99;t0=time.monotonic()
 # Source baseline is recomputed with paired map (not a hidden re-fit).
 def integ(m,i,l,r,A,planck):
  U=m.mom3(i,l,r,A)
  if planck:
   for t,wt in zip(gl,gw):
    f=(t+1)/2;u=l+(r-l)*f;R=m.t(u)-(u-c.lr);b=p._planck_difference(c.ef[None,:]/(p.KB_NATIVE_EV_K*c.model.tcmb0_K*np.exp(-u)),R)
    for k in range(5):U[k]+=wt/2*b*f**k
  return U
 for i,r in enumerate(he[1:N+1],1):
  l=he[i-1];h=r-l;mid=(l+r)/2;U=integ(M0,i,l,r,A,True);V=integ(M1,i,l,r,A,True);dU=V-U+integ(M1,i,l,r,DA,False);W=np.einsum('kjm,mrc->kjrc',L,U);dW=np.einsum('kjm,mrc->kjrc',L,dU)
  F0=0.;dF=0.;O=np.zeros((3,nr,314));dO=np.zeros_like(O);G=[];J=[]
  for j,u in enumerate([l,mid,r]):
   yy=(1-j/2)*v[i-1]+j/2*v[i];s,HH,Tr=c.snap(u,yy[0],yy[1]*3000,c.zero);a,w=M0.state(u);ap,wp=M1.state(u)
   f,o,df,do=pair(s,a,w,ap,wp,W[:,j],dW[:,j],mass[:,j]);F0+=f;O+=o;dF+=df;dO+=do
   gx=[];gt=[];ox=[];ot=[]
   for k in range(3):
    I=W[k,j]+dW[k,j];_,_,fx,px=xjvp(s,ap,wp,I,mass[k,j]);_,_,ft,pt,_,_=tjvp(c,s,ap,wp,I,yy[1]*3000,mass[k,j]);gx.append(fx);gt.append(ft/yy[1]);ox.append(px);ot.append(pt/yy[1])
   G.append([gx[0],gt[0]]);J.append(np.stack([ox,ot],axis=-1))
   if j==2 and i in [1,63,99,100,128,512,918,974,1773]:
    # Native finite control at resolvable geometry displacement, identical fixed gas.
    def own(a,w,I):
     rr,o0,_=p.step(s,a,np.zeros((nr,313)),w);jr=JumpResponse(s,a,w);out=[];gas=[]
     for k in range(3):
      b,c0,d=jr.apply(I[k]);out.append(mass[k,j]*o0+b+c0);gas.append(mass[k,j]*rr.dxHII_dln_a+d)
     return gas[0],np.array(out)
    f0,o0=own(a,w,W[:,j]);f1,o1=own(ap,wp,W[:,j]+dW[:,j]);checks.append(dict(step=i,base_out=rel(o,o0),base_gas_abs=float(abs(f-f0)),finite_geometry_out=rel(do,o1-o0),finite_geometry_gas_abs=float(abs(df-(f1-f0))),delta_gas=float(df)))
  # Coupled small difference midpoint equations. Thermal uses exact rational finite x difference at baseline midpoint.
  G=np.array(G);c0=np.array([0.,.5,1.]);G0=(1-c0)@G;G1=c0@G;xm=(v[i-1,0]+v[i,0])/2;T0=(v[i-1,1]+v[i,1])/2;H=np.interp(mid,c.ge,c.g['h'])*2.1842852410855023e-18;Tr=c.model.tcmb0_K*np.exp(-mid)/3000;B=1+c.model.f_he;sc=p.COMPTON_GAMMA_PER_T4_S_INV_K4*(Tr*3000)**4/H;b0=sc*xm/(B+xm)
  def thermal(dx):
   dm=(y[0]+dx)/2;db=sc*B*dm/((B+xm+dm)*(B+xm));b1=b0+db;return ((1-h*(2+b1)/2)*y[1]+h*db*(Tr-T0))/(1+h*(2+b1)/2)
  # Newton on small root only; gas dependence first order, rational thermal exact.
  dx=y[0]
  for _ in range(4):
   tn=thermal(dx);r0=dx-y[0]-h*(dF+G0@y+G1@np.array([dx,tn]));dm=(y[0]+dx)/2;dbx=sc*B/(2*(B+xm+dm)**2);b1=b0+sc*B*dm/((B+xm+dm)*(B+xm));dt=h*dbx*(Tr-T0-(tn+y[1])/2)/(1+h*(2+b1)/2);dx-=r0/(1-h*(G1[0]+G1[1]*dt))
  yn=np.array([dx,thermal(dx)]);maxres=max(maxres,abs(dx-y[0]-h*(dF+G0@y+G1@yn)))
  for j in range(3):dO+=np.einsum('krci,i->krc',J[j],(1-j/2)*y+j/2*yn)
  fr=1/np.expm1(c.tab.energy_eV/(p.KB_NATIVE_EV_K*c.model.tcmb0_K*np.exp(-r)));co,ls,mi=reconstruct(O,fr);A[i-1]=co;dc=np.zeros_like(co);dc[...,:3]=np.einsum('ak,krc->rca',C,dO);lims.extend([i,*q] for q in ls);mipos=min(mipos,mi)
  for q0 in ls:
   ray,ch=map(int,q0[:2]);base=O[:,ray,ch];dd=dO[:,ray,ch]
   try:hi,diag=analytic(base,fr[ch],dd,co[ray,ch]);dc[ray,ch,3:]=hi;act.append(dict(step=i,ray=ray,channel=ch,analytic=True))
   except Exception as err:
    act.append(dict(step=i,ray=ray,channel=ch,analytic=False,error=str(err)));raise
  DA[i-1]=dc;y=yn;ys.append(y.copy())
  if i%128==0 or i==N:
   print('step',i,'paired',y/ep,'seconds',time.monotonic()-t0,flush=True)
   np.savez_compressed(D/'PREFIX.npz',u=he[:i+1],dy=np.array(ys)/ep,last=A[i-1],last_d=DA[i-1]/ep,limits=np.array(lims))
 result=np.array(ys)/ep;expected=tar['dy'][:N+1,1];raw=np.load(P/'r118c4t_paired_wide/PAIRED.npz')['fd'][:N+1];fd=np.load(P/'r118c4t_paired_wide/FULL_FD_-2e-05.npz')
 out=dict(steps=N,eps=-ep,seconds=time.monotonic()-t0,terminal=result[-1].tolist(),analytic_terminal=expected[-1].tolist(),max_gap=np.max(abs(result-expected),axis=0).tolist(),prior_paired_gap=np.max(abs(raw-expected),axis=0).tolist(),root_residual=maxres,min_positive=mipos,limiter_count=len(lims),active=act,checks=checks,baseline_sha=sha(ref),scope='finite geometry/incident paired linear solve at fixed gas; gas response analytic linearization in separately represented tiny finite deviations; implicit paired x/T root and causal separate history; not exact full nonlinear paired rates')
 if N==1773:
  out['baseline_last_relative']=rel(A[-1],old['last']);out['last_tangent_relative']=rel(DA[-1]/ep,tar['last_d'][1]);out['same_limiter_keys']=bool(np.array_equal(np.array(lims)[:,:3],old['limits'][:,:3]))
 np.savez_compressed(D/'PAIRED.npz',u=he[:N+1],dy=result,last=A[-1],last_d=DA[-1]/ep,limits=np.array(lims));(D/'PAIRED.json').write_text(json.dumps(out,indent=2,allow_nan=False,default=lambda x: float(x) if isinstance(x,np.floating) else int(x) if isinstance(x,np.integer) else bool(x) if isinstance(x,np.bool_) else str(x))+'\n');print(json.dumps(out,indent=2,default=lambda x: float(x) if isinstance(x,np.floating) else int(x) if isinstance(x,np.integer) else bool(x) if isinstance(x,np.bool_) else str(x)),flush=True)
if __name__=='__main__':main(int(sys.argv[1]) if len(sys.argv)>1 else 1773)
