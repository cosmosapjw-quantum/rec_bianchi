"""Independent finite-n EMLA rate provider on BOTH sides of Tm=Tr.
No use of canonical successful-capture table outside its support. The n-cutoff
model uses its own alpha, K, effective 2p->2s rate; beta is expressed in the
legacy Saha normalization for compatibility with the inherited departure owner.
Canonical two-photon table retained as separate ground-connected source.
"""
from pathlib import Path
import json,sys,math,time,hashlib
from types import SimpleNamespace,MethodType
from dataclasses import replace
import numpy as np
from scipy.interpolate import CubicHermiteSpline
import atomic_return as atom
import causal_preparation as m
from full_bianchi_hyrec.trajectory.primitive_rates import SAHA_COEFFICIENT_CGS,IONIZATION_ENERGY_EV
from full_bianchi_hyrec.trajectory.hmla_flrw import KB_NATIVE_EV_K as KN
D=Path(__file__).resolve().parent
RGRID=np.array([.9995,1.,1.0005]);TGRID=np.array([3027.5,3029.0,3031.0])*KN

def beta_legacy(a,Tr):return a*1e6*SAHA_COEFFICIENT_CGS*Tr**1.5*np.exp(-IONIZATION_ENERGY_EV/(4*Tr))/np.array([1.,3.])

def generate(N):
 A=np.empty((len(TGRID),len(RGRID),2));K=A.copy();B=A.copy();Q=np.empty((len(TGRID),len(RGRID)));RR=Q.copy();raw=[]
 for i,t in enumerate(TGRID):
  for j,r in enumerate(RGRID):
   z=atom.rates(N,t*r/atom.KB,t/atom.KB,128);raw.append(z);A[i,j]=z['alpha'];K[i,j]=z['K'];B[i,j]=z['beta'];Q[i,j]=z['return_coefficient_eV_m3_s'];RR[i,j]=z['R_2p2s_s_inv']
 # exact LTE result rather than storing roundoff from cancellation
 Q[:,1]=0
 path=D/f'FINITE_{N}_TABLE.npz';np.savez_compressed(path,Tr=TGRID,r=RGRID,alpha=A,K=K,beta=B,R=RR,return_heat=Q)
 legacy=beta_legacy(A[:,1],TGRID[:,None]);diff=float(np.max(abs(legacy/B[:,1]-1)));return path,dict(N=N,sha=m.sha(path),legacy_beta_relative_adjustment=diff,rows=raw)

class FiniteTable:
 def __init__(self,canonical,N):
  self.canonical=canonical;self.N=N;self.archive_path=canonical.archive_path;self.source_hashes=canonical.source_hashes
  z=np.load(D/f'FINITE_{N}_TABLE.npz');self.Tr=z['Tr'];self.r=z['r'];self.A=z['alpha'];self.K=z['K'];self.R=z['R'];self.Q=z['return_heat'];self.B=z['beta'];self.logA=np.log(self.A);der=(self.K/(self.A*self.Tr[:,None,None]*self.r[None,:,None])-1.5)/self.r[None,:,None]
  self.law=[CubicHermiteSpline(self.r,self.logA[j]-self.logA[j,1],der[j],axis=0,extrapolate=False) for j in range(len(self.Tr))]
  self.base=np.log(self.A[:,1]);self.logR=np.log(self.R[:,1]);self.two=canonical.two_photon_rates_s_inv
 def interp(self,Tr,a):
  assert self.Tr[0]<=Tr<=self.Tr[-1],('finite table Tr',Tr)
  t=(Tr-self.Tr[0])/(self.Tr[-1]-self.Tr[0]);q=(self.Tr-self.Tr[0])/(self.Tr[-1]-self.Tr[0]);w=np.array([np.prod([(t-q[j])/(q[i]-q[j]) for j in range(len(q)) if j!=i]) for i in range(len(q))]);return np.tensordot(w,a,axes=1)
 def evaluate(self,*,radiation_temperature_eV_rescaled,matter_to_radiation_temperature_ratio,fsR=1.,meR=1.):
  Tr=float(radiation_temperature_eV_rescaled);r=float(matter_to_radiation_temperature_ratio);assert fsR==meR==1. and self.r[0]<=r<=self.r[-1],('finite table ratio',r)
  eq=np.exp(self.interp(Tr,self.base));l=self.interp(Tr,np.array([f(r) for f in self.law]));der=self.interp(Tr,np.array([f(r,1) for f in self.law]));a=eq*np.exp(l);d=eq*np.expm1(l);K=Tr*r*a*(1.5+r*der);assert np.all(a>0) and np.all(K>0)
  return SimpleNamespace(alpha_m3_s=a,alpha_equilibrium_m3_s=eq,delta_alpha_m3_s=d,beta_s_inv=beta_legacy(eq,Tr),R_2p2s_s_inv=float(np.exp(self.interp(Tr,self.logR))),d_alpha_d_Tm_over_Tr_m3_s=a*der,A1s_s_inv=self.two[0],A2s_s_inv=self.two[1],A3s3d_s_inv=self.two[2],A4s4d_s_inv=self.two[3])
 def return_heat(self,Tr,r):
  # interpolate Q/(1-r) on each side, preserving exact zero at LTE.
  assert self.r[0]<=r<=self.r[-1]
  q=self.Q[:,[0,2]]/(1-self.r[[0,2]])[None,:];f=(r-self.r[0])/(self.r[-1]-self.r[0]);v=float(self.interp(Tr,q[:,0]*(1-f)+q[:,1]*f));assert v>0;return (1-r)*v

def check(N,table):
 rows=[]
 for T,r in [(3028.0,.99975),(3028.5,1.0002),(3030.1,1.),(3029.2,1.00035)]:
  Tr=T*KN;v=table.evaluate(radiation_temperature_eV_rescaled=Tr,matter_to_radiation_temperature_ratio=r);exact=atom.rates(N,Tr*r/atom.KB,Tr/atom.KB,128);K=Tr*r*(1.5*v.alpha_m3_s+r*v.d_alpha_d_Tm_over_Tr_m3_s)
  ae=float(np.max(abs(v.alpha_m3_s/np.array(exact['alpha'])-1)));ke=float(np.max(abs(K/np.array(exact['K'])-1)));re=abs(v.R_2p2s_s_inv/exact['R_2p2s_s_inv']-1);q=table.return_heat(Tr,r);qe=abs(q-exact['return_coefficient_eV_m3_s'])/max(abs(exact['return_coefficient_eV_m3_s']),exact['return_gross_eV_m3_s']*1e-10)
  assert max(ae,ke,re)<2e-5 and qe<.01,(N,T,r,ae,ke,re,qe)
  rows.append(dict(T=T,r=r,alpha_rel=ae,K_rel=ke,R_rel=re,return_rel=qe))
 return rows

def bind(p,N,ret=False):
 tab=FiniteTable(p.ctx.model.table,N);p.ctx.model=replace(p.ctx.model,table=tab)
 # Use the exact inherited source transcription with the Tm<=Tr guard ONLY
 # replaced by the independently sampled finite-provider support. No rewrite
 # to the canonical code or canonical table. The independent code's ratio
 # checks are in FiniteTable.evaluate and the step domain below.
 path=D.parent/'r118c4s_wide_atomic/generated.py';s=path.read_text();old='and Tm_K>0 and Tm_K<=source.tcmb0_K*(1+z)*(1+1e-12)):';new='and Tm_K>0):';assert s.count(old)==1;ns=dict(vars(p.m0.fs));exec(compile(s.replace(old,new),'finite_population_owner','exec'),ns);pop=ns['populate_wide']
 def owner(u,xx,T,J,ms):
  Q,_=p.G.graph(T,'wide');q,_=p.z.geo_mask(Q,p.En,p.nu0,p.coef*np.sqrt(T),p.x[0],p.x[-1]);a,w=p.m.state(u)
  off,ss=pop(replace(p.ctx.model,H=p.H(u)),z=np.expm1(-u),xHII=xx,xe=xx,Tm_K=T,incoming_virtual=p.ctx.zero[:311],incoming_lyman=p.ctx.zero[311:],Q=q)
  f0,f1,end,*_=p.z.affine_block(ss,off,a,w,J,ms);return f0,f1,end,(ss,off,a,w)
 def domain(i,tp):
  l,r=p.he[i-1:i+1];mid=(l+r)/2;Trl,Trm,Trr=p.Tr0*np.exp(-np.array([l,mid,r]))/3000
  lo=max(p.Ts[0]/3000,2*p.Ts[0]/3000-tp,Trr*tab.r[0],2*Trm*tab.r[0]-tp)*(1+1e-12)
  hi=min(p.Ts[-1]/3000,2*p.Ts[-1]/3000-tp,Trr*tab.r[-1],2*Trm*tab.r[-1]-tp)*(1-1e-12)
  assert tab.r[0]<=tp/Trl<=tab.r[-1] and p.Ts[0]<=3000*tp<=p.Ts[-1]
  return lo,hi
 p.owner=owner;p.domain=domain
 if ret:
  import extend
  from extend import thermal_balance
  base=p.live_block
  def block(i,xp,xn,tp,tn,J,yp,A,mode):
   z=base(i,xp,xn,tp,tn,J,yp,A,mode);l,r=p.he[i-1:i+1];u=(l+r)/2;dt=r-l;T=1500*(tp+tn);Tr=p.Tr0*np.exp(-u);x=(xp+xn)/2;q=tab.return_heat(KN*Tr,T/Tr)*dt*p.nh0*np.exp(-3*u)*x*x/p.H(u)
   z['thermal']=thermal_balance(xp,xn,tp,tn,dt,p.Tr0*np.exp(-l)/3000,p.Tr0*np.exp(-r)/3000,Tr,p.H(u),z['thermal']['recoil'],z['thermal']['owned']+q,p.ctx.model.f_he,p.m0.p.COMPTON_GAMMA_PER_T4_S_INV_K4);z['return_eV_H']=float(q);return z
  p.live_block=block
 return tab
if __name__=='__main__':
 src=m.classical.source();rows=[]
 for N in [8,20]:
  path,meta=generate(N);tab=FiniteTable(src.table,N);meta['heldout']=check(N,tab);rows.append(meta);print('FINITE',N,meta['legacy_beta_relative_adjustment'],meta['heldout'],flush=True)
 m.put(D/'FINITE_PROVIDER.json',dict(scope='new finite-n EMLA rate data from actual atomic integrals, not extrapolated canonical data; legacy Saha normalization adjustment recorded',models=rows))
