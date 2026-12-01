"""Independent H-only classical/EMLA comparator; no full-line transfer."""
from pathlib import Path
import hashlib,json,math,time
import numpy as np
from scipy.integrate import solve_ivp
from numpy.polynomial.legendre import leggauss
from full_bianchi_hyrec.trajectory.standalone import make_source
from full_bianchi_hyrec.trajectory.primitive_rates import OriginalHyRecPrimitiveRateTable, SAHA_COEFFICIENT_CGS, IONIZATION_ENERGY_EV
from full_bianchi_hyrec.trajectory.hmla_flrw import KB_NATIVE_EV_K as KB, LYA_FACT_CM3, LAMBDA_2S1S_S_INV as L, COMPTON_GAMMA_PER_T4_S_INV_K4 as COMPTON
D=Path(__file__).resolve().parent
ARCH=D.parents[1]/'archive/inputs/original_hyrec_oct2012/HyRec_Oct2012.zip'
A21=6.2649e8
MU,W=leggauss(32);W=W/2
def source():
 assert hashlib.sha256(ARCH.read_bytes()).hexdigest()=='48cd597519606cdafd0ee6405b781d28467cd323278d16596055a8d0577a1d27'
 return make_source(OriginalHyRecPrimitiveRateTable.from_archive(ARCH))
def qss(a,b,d,w,x):
 y=(a+4*d*w*(1-x))/(b+d+4*d*w);return y,-d*((1+4*w)*a-4*b*w*(1-x))/(b+d+4*d*w)
def escape(tau,shear):
 f=1+shear*(3*MU**2-1)
 if np.min(f)<=0 or tau<=0:raise ValueError('nonmonotone directional redshift')
 return float(np.dot(W,f*(-np.expm1(-tau/f)))/tau)
def alpha(t):
 t4=t/1e4
 return 4.309e-19*t4**(-.6166)/(1+.6703*t4**.5300)
def geometry(src,u,qref,same_h):
 z=np.expm1(-u);h,n=src.cosmology(z);hr,_=src.cosmology(1600.)
 s=qref*hr*((1+z)/1601.)**3
 return (h if same_h else math.hypot(h,s)),n,s
def rate(src,u,x,tm,model,qref=0.,same_h=False):
 z=np.expm1(-u);h,n,s=geometry(src,u,qref,same_h)
 if not (0<x<1):raise ValueError('x outside simplex')
 tr=src.tcmb0_K*(1+z);r=tm/tr;tr_ev=KB*tr
 if not .1<=r<=1.:raise ValueError('outside source temperature domain')
 nc=n*1e-6;ly=LYA_FACT_CM3*h/(nc*(1-x));ly=A21*escape(A21/ly,s/h)
 S=SAHA_COEFFICIENT_CGS*tr_ev**1.5*np.exp(-IONIZATION_ENERGY_EV/tr_ev)/nc
 if model.startswith('tla'):
  fudge=1.14 if model=='tla114' else 1.
  at=fudge*alpha(tm);ae=fudge*alpha(tr);beta=ae*1e6*SAHA_COEFFICIENT_CGS*tr_ev**1.5*np.exp(-IONIZATION_ENERGY_EV/(4*tr_ev))
  c=(L+3*ly)/(L+3*ly+beta)
  return -c*n/h*(at*(x*x-S*(1-x))+(at-ae)*S*(1-x))
 a=src.table.evaluate(radiation_temperature_eV_rescaled=tr_ev,matter_to_radiation_temperature_ratio=r)
 bs,bp=a.beta_s_inv;R=a.R_2p2s_s_inv
 den=(bs+L)*(bp+ly)+R*(bs+L+3*bp+3*ly)
 cs=(L*(bp+R+ly)+3*R*ly)/den
 cp=(ly*(bs+3*R+L)+R*L)/den
 return float(-n/h*np.dot(a.alpha_m3_s*(x*x-S*(1-x))+S*(1-x)*a.delta_alpha_m3_s,[cs,cp]))
def run(src,model,q=0.,same_h=False,method='Radau',tol=1e-8,*,u0=-np.log(1601),u1=-np.log(901),ic=None,nq=701):
 # common initial equilibrium-offset state, not separate fitted initial conditions
 if ic is None:
  x0=src.hydrogen_post_saha_initial(1600.)
  tr=src.tcmb0_K*1601
  ic=[x0,1-src.initial_Tm_steady_K(1600.,x0)/tr]
 def rhs(u,y):
  x,delta=y;tr=src.tcmb0_K*np.exp(-u);H,nh,s=geometry(src,u,q,same_h)
  B=COMPTON*tr**4*x/(H*(1+src.f_he+x))
  return [rate(src,u,x,tr*(1-delta),model,q,same_h),1-(1+B)*delta]
 u=np.linspace(u0,u1,nq);t=time.monotonic()
 s=solve_ivp(rhs,(u0,u1),ic,method=method,rtol=tol,atol=[tol*.01,tol*1e-5],t_eval=u)
 assert s.success,s.message
 assert np.all((s.y[0]>0)&(s.y[0]<1)) and np.all((s.y[1]>=0)&(s.y[1]<.9))
 z=np.expm1(-u);tm=src.tcmb0_K*np.exp(-u)*(1-s.y[1])
 return dict(u=u,z=z,x=s.y[0],delta=s.y[1],tm=tm),dict(model=model,q=q,same_h=same_h,method=method,tol=tol,nfev=s.nfev,njev=s.njev,nlu=s.nlu,seconds=time.monotonic()-t,ic=list(ic))
def main():
 src=source();raw={};rows={}
 lanes=[('tla','tla',0,False,'Radau',1e-9),('tla114','tla114',0,False,'Radau',1e-9),('emla','emla',0,False,'Radau',1e-9),('emla_bdf','emla',0,False,'BDF',1e-9),('emla_fine','emla',0,False,'Radau',1e-11),('emla_fixed_plus','emla',.1,True,'Radau',1e-9),('emla_density_plus','emla',.1,False,'Radau',1e-9),('emla_density_minus','emla',-.1,False,'Radau',1e-9)]
 for tag,m,q,sh,met,tol in lanes:
  a,r=run(src,m,q,sh,met,tol)
  raw.update({tag+'_'+k:v for k,v in a.items()})
  r['samples']={str(z):dict(x=float(np.interp(z,a['z'][::-1],a['x'][::-1])),tm=float(np.interp(z,a['z'][::-1],a['tm'][::-1]))) for z in [1500,1300,1100,900]}
  rows[tag]=r;print(tag,r['samples']['1100'],r['nfev'],flush=True)
 def diff(a,b):
  return {k:float(np.max(abs(raw[a+'_'+k]-raw[b+'_'+k]))) for k in ['x','tm']}
 hist=np.load(D.parent/'r118c4al_geometric_owner/center_match_geo_event_joint_16_1773_fixed_s1.npz')
 u=hist['u'];x=hist['gas_x'];T=hist['gas_T'];tr=src.tcmb0_K*np.exp(-u[0]);B=COMPTON*tr**4*x[0]/(src.cosmology(np.expm1(-u[0]))[0]*(1+src.f_he+x[0]))
 archive=dict(z=float(np.expm1(-u[0])),initial_x=float(x[0]),initial_Tm=float(T[0]),initial_Tr=float(tr),native_first_dx=float(x[1]-x[0]),native_first_dT=float(T[1]-T[0]),source_dxdu=rate(src,u[0],x[0],T[0],'emla'),classical_dTdu=float(-2*T[0]+B*(tr-T[0])),native_first_du=float(u[1]-u[0]))
 np.savez_compressed(D/'C1_CURVES.npz',**raw)
 out=dict(scope='H-only EMLA/TLA with neutral helium, local thermal bath, prescribed LRS shear background; not full angle-resolved REC or physical full-history reference',lanes=rows,comparisons={tag:diff(tag,'emla_fine') for tag in rows if tag!='emla_fine'},signed_shear_diff=diff('emla_density_plus','emla_density_minus'),archive_initial=archive,rate_hashes=dict(src.table.source_hashes))
 (D/'C1_RESULT.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n')
 print(json.dumps(out['comparisons'],indent=2),flush=True)
if __name__=='__main__':main()
