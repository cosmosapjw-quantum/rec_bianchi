"""Live native retarded HII owner + variable-capacity thermal reservoir.
Reduced prescribed geometry, H-only atomic source, controlled bath, not new microphysics."""
from pathlib import Path
import sys,json,hashlib,time,gzip,subprocess
import numpy as np
from scipy.optimize import brentq
from scipy.interpolate import CubicSpline
from numpy.polynomial.legendre import leggauss
from copy import copy
from types import SimpleNamespace
from dataclasses import replace
D=Path(__file__).resolve().parent;P=D.parent;Y=P/'r118c4aa_physical_packet';H=Path.home()
sys.path.insert(0,str(Y))
import importlib.util
spec=importlib.util.spec_from_file_location("c4aa_retarded",Y/"retarded.py");r=importlib.util.module_from_spec(spec);sys.modules[spec.name]=r;spec.loader.exec_module(r)
import thermal as th
context,p,Map,L,mass,reconstruct,Graph,affine,populate=(getattr(r,n) for n in ("context","p","Map","L","mass","reconstruct","Graph","affine","populate"))
from thermal import KB,EV
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def setup():
 src=json.loads((Y/'SOURCE_ID.json').read_text());z=P/'r118c4x_thomson_feedback/libvig.so.gz'
 assert sha(z)==src['compressed_source_sha']
 V=H/'worktrees/vigilode-vr0-mission-reset-20261129';v='4f5a186429ae9874ac2eb0c1718afca19c9889fe'
 for f,expected in [('directed.rs','668d88f03ebfccdfde54867a5ab544691d796edb8f9f267d7cc5ad3a0fa1a4ef'),('damped_moments.rs','1fb0a91c9aef538f2459cf86154091610132fddba1bcd0235b68019fe409911c')]:
  raw=subprocess.check_output(['git','-C',str(V),'show',v+':crates/rodas5p-core/src/'+f]);assert hashlib.sha256(raw).hexdigest()==expected
 tmp=H/'r118c4ac_vig_target';assert not tmp.exists();tmp.mkdir()
 f=tmp/'libc4x_vig_probe.so';f.write_bytes(gzip.decompress(z.read_bytes()));assert sha(f)==src['abi_sha']
 src['abi_path']=str(f);src['vigilode_current_commit']=v;src['prior_thermal_sha']=sha(Y/'thermal.py');src['prior_retarded_sha']=sha(Y/'retarded.py')
 (D/'SOURCE_ID.json').write_text(json.dumps(src,indent=2)+'\n')
def thermal_step(T,B,rg,C0,Cg,b,lam,h,Tr0,Tr1,nsub,vig=None):
 """Integrate T and U=C0*(B+rg B^2/2) at frozen midpoint gas fraction."""
 if vig is not None:
  assert rg==0
  z,it=vig.step(T,b,h,Tr0,Tr1,B,Cg,C0,lam)
  comp=b*(h*(Tr0+Tr1)/2-it[0]);ad=2*it[0];ex=lam*(it[0]-it[1])
  return z[0],z[1],np.array([comp,ad,ex,2*C0*it[1],0.,0.])
 U=C0*B*(1+.5*rg*B);initial_U=U;initial_T=T;L=np.zeros(6);dt=h/nsub
 for j in range(nsub):
  Tr=Tr0+(Tr1-Tr0)*(j+.5)/nsub
  den=1+.5*dt*(b+2+lam);t0=(T+.5*dt*b*Tr)/den;theta=.5*dt*lam/den
  K=U+.5*dt*lam*Cg*t0;A=C0+.5*dt*(lam*Cg*(1-theta)+2*C0)
  Bm=2*K/(A+np.sqrt(A*A+2*rg*C0*K));Tm=t0+theta*Bm
  comp=dt*b*(Tr-Tm);ad=2*dt*Tm;ex=dt*lam*(Tm-Bm);bad=2*dt*C0*Bm
  dT=comp-ad-ex;dU=Cg*ex-bad
  residual=abs(C0*Bm*(1+.5*rg*Bm)-(U+.5*dU))
  T+=dT;U+=dU
  if T<=0 or U<=0:raise FloatingPointError(('midpoint endpoint positivity',T,U,h,nsub))
  B=2*U/(C0+np.sqrt(C0*C0+2*rg*C0*U))
  L[:5]+=[comp,ad,ex,bad,dt*lam*Cg*(Tm-Bm)**2/(Tm*Bm)]
  L[5]=max(L[5],residual)
 assert abs((U-initial_U)-(Cg*L[2]-L[3]))<2e-12 and abs((T-initial_T)-(L[0]-L[1]-L[2]))<2e-12
 return T,B,L
def run(rg,nsub,N=128,exact=False):
 c=context(128);ref=P/'r118c4h_goal_adjoint/goal_q3_128_-0.5.npz';z=np.load(ref);fullhe=z['he'];he=fullhe[:N+1];v=z['rows'][:N+1,1:3].copy();v[:,1]/=3000
 c.v=np.stack([np.interp(fullhe,c.he,c.v[:,j]) for j in range(c.v.shape[1])],axis=1);c.he=fullhe;nr=c.nr;phys=np.load(P/'r118c4z_spectral_split/JOINED.npz');assert np.array_equal(phys['u'],fullhe)
 sh=CubicSpline(fullhe,phys['base_S'],axis=0);hh=CubicSpline(fullhe,np.log(phys['base_h']));c1=copy(c);c1.clock=SimpleNamespace(S=lambda u:-.5*c.clock.S(u) if u<he[0] else sh(u));Fjoin=phys['base_y'][0,27:36].reshape(3,3);pj=c.n@np.linalg.inv(Fjoin);dj=np.linalg.norm(pj,axis=1);c1.n=pj/dj[:,None];c1.w=c.w/dj**3;c1.w/=c1.w.sum();m=Map(c1,1.)
 g=Graph(c);gl,gw=leggauss(5);A=np.zeros((N,nr,314,7));C0=5*(1+c.model.f_he+v[0,0]);Tr=lambda u:c.model.tcmb0_K*np.exp(-u)/3000;Hf=lambda u:np.exp(hh(u))*2.1842852410855023e-18
 y=v[0].copy();y[1]=.12*Tr(he[0]);B=.03*Tr(he[0]);nh=c.model.cosmology(np.expm1(-he[0]))[1];b0=p.COMPTON_GAMMA_PER_T4_S_INV_K4*(Tr(he[0])*3000)**4/Hf(he[0])*y[0]/(1+c.model.f_he+y[0]);sigma=6.5*b0*Hf(he[0])/(299792458.*nh)
 name='exact' if exact else f'r{rg:g}_n{nsub}';ys=[y.copy()];bs=[B];lims=[];mi=1e99;resmax=0.;root=0.;t0=time.monotonic();led=[];tmres=[];branches={}
 vig=None
 if exact:th.D=D;vig=th.Moments()
 for i,right in enumerate(he[1:],1):
  left=he[i-1];h=right-left;mid=(left+right)/2;U=m.mom3(i,left,right,A)
  for t,wt in zip(gl,gw):
   f=(t+1)/2;u=left+h*f;R0=m.t(u)-(u-c.lr);q=p._planck_difference(c.ef[None,:]/(p.KB_NATIVE_EV_K*c.model.tcmb0_K*np.exp(-u)),R0)
   for k in range(5):U[k]+=wt/2*q*f**k
  W=np.einsum('kjm,mrc->kjrc',L,U);ang=[m.state(u) for u in [left,mid,right]]
  def owner(u,yy,j):
   nonlocal resmax
   T=yy[1]*3000;Q,_=g.graph(T,'wide')
   off,s=populate(replace(c.model,H=Hf(u)),z=np.expm1(-u),xHII=yy[0],xe=yy[0],Tm_K=T,incoming_virtual=c.zero[:311],incoming_lyman=c.zero[311:],Q=Q)
   f,o,rr=affine(s,off,*ang[j],W[:,j],mass[:,j]);resmax=max(resmax,rr);return f,o
  y0=y.copy();oldB=B;f0,o0=owner(left,y0,0)
  def trial(dx,ret=False):
   xm=y0[0]+dx/2;Cg=1+c.model.f_he+xm;beta=p.COMPTON_GAMMA_PER_T4_S_INV_K4*(Tr(mid)*3000)**4/Hf(mid)*xm/Cg;nh=c.model.cosmology(np.expm1(-mid))[1];lam=nh*299792458.*sigma/Hf(mid)
   T,bath,a=thermal_step(y0[1],oldB,rg,C0,Cg,beta,lam,h,Tr(left),Tr(right),nsub,vig);yn=np.array([y0[0]+dx,T])
   f1,o1=owner(mid,(y0+yn)/2,1);f2,o2=owner(right,yn,2);rr=dx-h*(f0+f1+f2)
   return (rr,yn,bath,o0+o1+o2,a,Cg) if ret else rr
  width=max(1e-4,4*abs(v[i,0]-v[i-1,0]));dx=brentq(trial,max(-width,-.99*y0[0]),min(width,.99*(1-y0[0])),xtol=1e-19,rtol=1e-14)
  rr,y,B,O,z,Cg=trial(dx,True);root=max(root,abs(rr));comp,ad,ex,bad,entropy,rm=z;factor=1.5*KB*3000/EV
  Eg0=(1+c.model.f_he+y0[0])*y0[1];Eg1=(1+c.model.f_he+y[0])*y[1];Eb0=C0*oldB*(1+.5*rg*oldB);Eb1=C0*B*(1+.5*rg*B)
  chem=(y0[1]+y[1])/2*dx
  err=factor*((Eg1+Eb1)-(Eg0+Eb0)-Cg*(comp-ad)-chem+bad)
  led.append([err,factor*Cg*ex,factor*Cg*comp,factor*Cg*ad,factor*bad,factor*chem,entropy,rm]);tmres.append(y[1]/Tr(right))
  fr=1/np.expm1(c.tab.energy_eV/(p.KB_NATIVE_EV_K*c.model.tcmb0_K*np.exp(-right)));co,ls,mm=reconstruct(O,fr);A[i-1]=co;mi=min(mi,mm);lims.extend([i,*q] for q in ls);ys.append(y.copy());bs.append(B)
  if i%64==0:print(name,i,y.tolist(),B,flush=True)
 for q in g.stats:branches[q['branch']]=branches.get(q['branch'],0)+1
 yy=np.array(ys);ll=np.array(led);out=dict(case=name,rg=rg,nsub=nsub,exact_vigilode=exact,steps=N,seconds=time.monotonic()-t0,root=root,matrix_residual=resmax,min_positive=mi,limits=len(lims),final=yy[-1].tolist(),bath_final=B,ratio_min=min(tmres),ratio_max=max(tmres),energy_res_eV_H=float(max(abs(ll[:,0]))),exchange_eV_H=float(ll[:,1].sum()),entropy=float(ll[:,6].sum()) if not exact else None,midpoint_res=float(ll[:,7].max()),graphs=branches,damped_calls=vig.calls if exact else 0,damped_refused=vig.refused if exact else 0,source_sha=sha(ref),physical_sha=sha(P/'r118c4z_spectral_split/JOINED.npz'),scope='live HII root and retarded radiation; prescribed reduced geometry and controlled variable heat capacity; exact linear VigilODE comparator if r=0')
 assert root<1e-14 and resmax<1e-10 and mi>0 and min(tmres)>.1 and max(tmres)<=1 and out['energy_res_eV_H']<1e-11 and (exact or out['entropy']>=0)
 np.savez_compressed(D/(name+'.npz'),u=he,y=yy,Tb=np.array(bs),last=A[-1],ledger=ll,limits=np.array(lims));(D/(name+'.json')).write_text(json.dumps(out,indent=2,allow_nan=False)+'\n');print(json.dumps(out),flush=True)
if __name__=='__main__':
 if sys.argv[1]=='setup':setup()
 elif sys.argv[1]=='exact':run(0.,1,exact=True)
 else:run(float(sys.argv[1]),int(sys.argv[2]))
