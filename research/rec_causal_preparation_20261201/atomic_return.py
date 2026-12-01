"""Finite resolved nonrelativistic hydrogenic E1 bound/free atom.
Milne-related energy-resolved recombination/photoionization, explicit QSS
interior absorption and failed-capture return heat. No fit to thermal roots.
No direct ground-state capture, collisions, relativistic corrections or n>N.
"""
import math,json,sys,time,hashlib
from pathlib import Path
from functools import lru_cache
import numpy as np
from scipy.special import roots_laguerre,eval_genlaguerre,gammaln
from scipy.constants import physical_constants,alpha,m_e,m_p,h,hbar,c,k,e
D=Path(__file__).resolve().parent
mu=m_e*m_p/(m_e+m_p);a0=physical_constants['Bohr radius'][0]*m_e/mu;Eh=physical_constants['Hartree energy in eV'][0]*mu/m_e;ta=hbar/(Eh*e);KB=k/e

def norm(n,l):return (2/n)**1.5*math.exp(.5*(gammaln(n-l)-math.log(2*n)-gammaln(n+l+1)))
def bound_radial(n,l,r):return norm(n,l)*(2*r/n)**l*np.exp(-r/n)*eval_genlaguerre(n-l-1,2*l+1,2*r/n)

def radial_cont(n,l,L,E):
 """Energy-normalized Coulomb continuum dipole integral in atomic units.
 Laplace transform of 1F1 followed by Pfaff transform to finite polynomial.
 """
 E=np.asarray(E,float);assert np.all(E>0) and abs(L-l)==1
 p=np.sqrt(2*E/Eh);eta=-1/p;a=L+1-1j*eta;cc=2*L+2;s=1/n+1j*p;w=2j*p/s;z=w/(w-1)
 # C_l from attractive Coulomb normalization; use stable C_0 and recurrence.
 C=np.sqrt(2*np.pi*eta/np.expm1(2*np.pi*eta))*(2**L/math.factorial(2*L+1))
 for q in range(1,L+1):C*=np.hypot(q,eta)
 fac=np.sqrt(2/(np.pi*p))*C*p**(L+1)*norm(n,l)*(2/n)**l
 out=np.zeros_like(p,complex)
 for j in range(n-l):
  b=l+L+4+j;N=b-cc;assert N>=0
  coeff=(-1)**j*math.comb(n+l,n-l-1-j)*(2/n)**j/math.factorial(j)
  poly=np.ones_like(p,complex);term=np.ones_like(p,complex)
  for m in range(1,N+1):
   term*=((a+m-1)*(-N+m-1)/(cc+m-1)/m)*z;poly+=term
  integ=math.factorial(b-1)*s**(-b)*np.exp(-a*np.log(1-w))*poly
  out+=coeff*integ
 ans=fac*out
 # Regular Coulomb radial solution is real; test phase/cancellation at every point.
 assert np.max(abs(ans.imag))<2e-7*max(float(np.max(abs(ans.real))),1e-280),(n,l,L,float(np.max(abs(ans.imag))),float(np.max(abs(ans.real))))
 return ans.real

def sigma(n,l,E):
 E=np.asarray(E,float);omega=E/Eh+1/(2*n*n);s=np.zeros_like(E)
 for L in [l-1,l+1]:
  if L>=0:s+=max(l,L)/(2*l+1)*radial_cont(n,l,L,E)**2
 return 4*np.pi**2*alpha*a0*a0/3*omega*s

def stobbe(E):
 p=np.sqrt(2*np.asarray(E)/Eh)
 return 2**9*np.pi**2*alpha*a0*a0/3*np.exp(-4*np.arctan(p)/p)/((1+p*p)**4*(-np.expm1(-2*np.pi/p)))

@lru_cache(None)
def rule(nq):return roots_laguerre(nq)
@lru_cache(None)
def transitions(N):
 levels=[(n,l) for n in range(2,N+1) for l in range(n)];A=np.zeros((len(levels),len(levels)));x,w=rule(64)
 for i,(n,l) in enumerate(levels):
  for j,(m,L) in enumerate(levels):
   if n<=m or abs(l-L)!=1:continue
   d=1/n+1/m;r=x/d
   # Remove common exp(-x) analytically from bound radial product.
   r1=norm(n,l)*(2*r/n)**l*eval_genlaguerre(n-l-1,2*l+1,2*r/n)
   r2=norm(m,L)*(2*r/m)**L*eval_genlaguerre(m-L-1,2*L+1,2*r/m)
   dip=float(np.dot(w,r**3*r1*r2)/d);om=1/(2*m*m)-1/(2*n*n)
   A[j,i]=(4/3)*alpha**3/ta*om**3*max(l,L)/(2*l+1)*dip*dip
 return levels,A

def saha(n,l,T):return (2*l+1)*(2*np.pi*hbar*hbar/(mu*k*T))**1.5*np.exp(Eh/(2*n*n*KB*T))
def integrals(n,l,Tm,Tr,nq):
 q,w=rule(nq);chi=Eh/(2*n*n);tr=KB*Tr;tm=KB*Tm
 def W(E):
  nu=(chi+E)*e/h;return 8*np.pi/c**2*nu**2*sigma(n,l,E)*e/h/(-np.expm1(-(chi+E)/tr))
 E=tr*q;u=w*W(E)*tr*np.exp(-chi/tr);B=float(u.sum());Be=float(u@E)
 E=tm*q;u=w*W(E)*tm*(2*l+1)*(2*np.pi*hbar*hbar/(mu*k*Tm))**1.5;A=float(u.sum());Ae=float(u@E)
 return A,Ae,B,Be

def rates(N,Tm,Tr,nq):
 levels,sp=transitions(N);g=np.array([2*l+1 for n,l in levels]);bound=np.array([-Eh/(2*n*n) for n,l in levels]);R=np.zeros_like(sp)
 ii,jj=np.where(sp>0);z=(bound[jj]-bound[ii])/(KB*Tr);occ=1/np.expm1(z)
 R[ii,jj]=sp[ii,jj]*(1+occ);R[jj,ii]=sp[ii,jj]*(g[jj]/g[ii])*occ
 ab=np.array([integrals(n,l,Tm,Tr,nq) for n,l in levels]);A,K,B,D=ab.T
 eq=np.array([saha(n,l,Tr) for n,l in levels]);S=R*eq[None,:];db=float(np.max(abs(S-S.T))/max(np.max(abs(S)),1e-300));assert db<2e-13
 # Absorbing interfaces (2s,2p), transient n>=3. Orientation dest,source.
 M=np.diag(B[2:]+R[:,2:].sum(0))-R[2:,2:];U=np.linalg.solve(M,np.c_[A[2:],K[2:],R[2:,:2]])
 assert np.min(U)>=0
 aa=A[:2]+R[:2,2:]@U[:,0];kk=K[:2]+R[:2,2:]@U[:,1];bb=B[:2]+B[2:]@U[:,2:];ee=D[:2]+D[2:]@U[:,2:]
 P=np.linalg.solve(M.T,np.c_[R[:2,2:].T,B[2:]]);assert np.min(P)>=0;mass=float(np.max(abs(P.sum(1)-1)));assert mass<1e-11
 heat=float(D[2:]@U[:,0]-B[2:]@U[:,1]);gross=float(D[2:]@U[:,0]+B[2:]@U[:,1]);
 # Exact energy moment relation in LTE (not assumed for unequal temperatures).
 if Tm==Tr:
  assert np.max(abs(A-eq*B)/A)<2e-12 and np.max(abs(K-eq*D)/K)<2e-12
  assert np.max(abs(aa-eq[:2]*bb)/aa)<2e-12 and np.max(abs(kk-eq[:2]*ee)/kk)<2e-12 and abs(heat)<2e-12*gross
 eff_R=R[:2,:2]+R[:2,2:]@U[:,2:]; assert abs(eff_R[1,0]/eff_R[0,1]-3)<2e-11
 return dict(N=N,Tm=Tm,Tr=Tr,nq=nq,levels=len(levels),R_2p2s_s_inv=float(eff_R[0,1]),alpha=aa.tolist(),K=kk.tolist(),beta=bb.tolist(),beta_E=ee.tolist(),mean=(kk/aa).tolist(),ion_mean=(ee/bb).tolist(),return_coefficient_eV_m3_s=heat,return_gross_eV_m3_s=gross,absorption_partition_error=mass,bound_balance_error=db,cond=float(np.linalg.cond(M)))

def main():
 t=time.monotonic();E=np.geomspace(1e-5,100,100);err=float(np.max(abs(sigma(1,0,E)/stobbe(E)-1)));assert err<2e-9,err
 # Explicit source-independent check of analytic radial integrals against known 1s->2p Einstein A.
 # transitions() omits ground by design; evaluate the known n=2, l=1 ->1s integral directly.
 q,w=rule(64);r=q/1.5;dip=float(np.dot(w,r**3*norm(2,1)*r*norm(1,0))/1.5);A21=(4/3)*alpha**3/ta*(3/8)**3/3*dip*dip
 assert abs(A21/6.265e8-1)<.002
 sys.path.insert(0,str(D.parent/'rec_independent_20261201'));import classical
 src=classical.source();hist=np.load(D.parent/'r118c4al_geometric_owner/center_match_geo_event_joint_16_1773_fixed_s1.npz');u0=float(hist['u'][0]);Tr=src.tcmb0_K*np.exp(-u0);Tm=float(hist['gas_T'][0]);x=float(hist['gas_x'][0]);H=5.214431336164313e-14;nh=src.cosmology(np.expm1(-u0))[1];fac=nh*x*x/H;dt=float(hist['u'][1]-u0);rows=[]
 canonical=src.table.evaluate(radiation_temperature_eV_rescaled=classical.KB*Tr,matter_to_radiation_temperature_ratio=Tm/Tr)
 for N in [3,4,6,8]:
  for ratio in [Tm/Tr,1.,.99,.9,1.00001]:
   z=rates(N,Tr*ratio,Tr,128);z['ratio']=ratio;z['return_eV_per_H_per_u']=fac*z['return_coefficient_eV_m3_s'];z['return_eV_per_H_first_interval']=fac*dt*z['return_coefficient_eV_m3_s'];z['alpha_relative_to_canonical_at_initial']= (np.array(z['alpha'])/canonical.alpha_m3_s).tolist() if ratio==Tm/Tr else None
   if ratio!=1: assert z['return_coefficient_eV_m3_s']*(1-ratio)>0,(N,ratio,z)
   rows.append(z);print('N',N,'r',ratio,'alpha',z['alpha'],'Q/du',z['return_eV_per_H_per_u'],'Qdt',z['return_eV_per_H_first_interval'],flush=True)
 quadrature=[]
 for N in [4,8]:
  a=rates(N,Tm,Tr,64);b=rates(N,Tm,Tr,128);quadrature.append(dict(N=N,alpha_max_rel=float(np.max(abs(np.array(a['alpha'])/b['alpha']-1))),mean_max_rel=float(np.max(abs(np.array(a['mean'])/b['mean']-1))),return_rel=abs(a['return_coefficient_eV_m3_s']/b['return_coefficient_eV_m3_s']-1)))
 j=dict(scope='finite resolved nonrelativistic hydrogenic E1 atom n=2..N, Planck Tr and Maxwell Tm, QSS; no full microscopic all-level owner or nonthermal kernel',stobbe_max_rel=err,A21_s_inv=A21,Tr=Tr,Tm=Tm,x=x,nh=nh,H=H,dt=dt,canonical_alpha_m3_s=canonical.alpha_m3_s.tolist(),canonical_beta_s_inv=canonical.beta_s_inv.tolist(),rows=rows,quadrature=quadrature,seconds=time.monotonic()-t,missing_cooling_C4BC_eV_per_H=-1.8103346818432754e-5)
 (D/'ATOMIC_RETURN.json').write_text(json.dumps(j,indent=2,allow_nan=False)+'\n');print('DONE',err,A21,quadrature,flush=True)
if __name__=='__main__':main()
