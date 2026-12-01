"""Actual primitive-table derivative/realizability audit; no rate-table mutation."""
from pathlib import Path
import json,math,hashlib,time
import numpy as np
from classical import source,KB
from full_bianchi_hyrec.trajectory.primitive_rates import (_stencil,_cubic_weights_and_derivative,TR_MIN_EV,TR_MAX_EV,N_TR,N_TM,TM_OVER_TR_MIN,TM_OVER_TR_MAX)
D=Path(__file__).resolve().parent
def curvature(f):return np.array([1-f,3*f-2,1-3*f,f])
def summarize(r,l1,l2):
 return 1.5*r+r*r*l1,1.5*r*r+2*r**3*l1+r**4*l2
def logs(table,t,r,forced=None):
 j,fj,dj=_stencil(math.log(t),math.log(TR_MIN_EV),math.log(TR_MAX_EV),N_TR)
 i,fi,di=_stencil(r,TM_OVER_TR_MIN,TM_OVER_TR_MAX,N_TM)
 if forced is not None:i=forced;fi=(r-TM_OVER_TR_MIN)/di-i
 v=table.log_alpha[:,i-1:i+3,j-1:j+3]@_cubic_weights_and_derivative(fj)[0]
 w,dw=_cubic_weights_and_derivative(fi)
 l=v@w;l1=v@dw/di;l2=v@curvature(fi)/di**2
 return l,l1,l2,i
def atoms(m,v,lo):
 if not (0<=lo<m and v>0):raise ValueError('invalid positive two-atom law')
 hi=m+v/(m-lo);p=(m-lo)/(hi-lo)
 return np.array([lo,hi]),np.array([1-p,p])
def reweight(r0,r,en,w):
 z=w*np.exp(-(1/r-1/r0)*en);s=z.sum()
 return float((r0/r)**1.5*s),float(np.dot(z,en)/s)
def return_heat(en,J,r):
 en=np.asarray(en,float);J=np.asarray(J,float)
 assert np.array_equal(J,J.T) and J.min()>=0 and r>0
 f=np.exp(-(1/r-1)*en)
 return float(.5*np.sum((en[None,:]-en[:,None])*J*(f[:,None]-f[None,:])))
def main():
 t0=time.monotonic();src=source();table=src.table;Ts=np.geomspace(TR_MIN_EV,TR_MAX_EV,N_TR);Ts[0]=TR_MIN_EV;Ts[-1]=TR_MAX_EV
 rs=np.linspace(TM_OVER_TR_MIN,TM_OVER_TR_MAX,N_TM);rq=np.sort(np.r_[rs,(rs[1:]+rs[:-1])/2])
 results=[];viol=[];parity=0.;fd=0.;jumps=[]
 for t in Ts:
  for r in rq:
   l,l1,l2,i=logs(table,float(t),float(r));m,v=summarize(r,l1,l2)
   results.append([t,r,*l,*l1,*l2,*m,*v])
   if m.min()<0 or v.min()<0:viol.append(dict(Tr_eV=float(t),r=float(r),mean_theta=m.tolist(),var_theta2=v.tolist()))
   if r in (rq[0],rq[-1],rq[25],rq[51]):
    a=table.evaluate(radiation_temperature_eV_rescaled=t,matter_to_radiation_temperature_ratio=r)
    parity=max(parity,float(np.max(abs(np.exp(l)*1e-6/a.alpha_m3_s-1))),float(np.max(abs(l1-a.d_alpha_d_Tm_over_Tr_m3_s/a.alpha_m3_s))))
  for k in range(2,N_TM-2):
   r=rs[k];_,l1,l2,_=logs(table,t,r,k-1);_,p1,p2,_=logs(table,t,r,k)
   jumps.append([t,r,*((l1-p1)*r*r),*(summarize(r,l1,l2)[1]-summarize(r,p1,p2)[1])])
 # Independent finite difference at genuine interior points, not at derivative-jump knots
 for t in [.01,.1,.26,.39]:
  for r in [.17,.53,.975,.997]:
   h=1e-5;lm,lm1,*_=logs(table,t,r-h);lp,lp1,*_=logs(table,t,r+h);l,l1,l2,_=logs(table,t,r)
   fd=max(fd,float(np.max(abs((lp-lm)/(2*h)-l1))),float(np.max(abs((lp1-lm1)/(2*h)-l2))))
 hist=np.load(D.parent/'r118c4al_geometric_owner/center_match_geo_event_joint_16_1773_fixed_s1.npz')
 cases=[]
 for idx in [0,1,886,1472,1773]:
  t=KB*src.tcmb0_K*np.exp(-hist['u'][idx]);r=float(hist['gas_T'][idx]*KB/t)
  l,l1,l2,_=logs(table,t,r);m,v=summarize(r,l1,l2);mean=t*m
  # Two-temperature mean kinetic energy of successful captures, not total owner.
  row=dict(index=idx,Tr_eV=float(t),ratio=r,mean_eV=mean.tolist(),variance_eV2=(t*t*v).tolist(),thermal_per_particle_eV=float(1.5*t*r),mean_over_capacity=(mean/(1.5*t*r)).tolist())
  cases.append(row)
 # two laws matched at r=.98, both genuine positive distributions (if possible)
 continuation=[]
 for idx in [0,886,1773]:
  t=KB*src.tcmb0_K*np.exp(-hist['u'][idx]);r0=.98
  l,l1,l2,_=logs(table,t,r0);m,v=summarize(r0,l1,l2)
  for a in range(2):
   if min(m[a],v[a])<=0:continue
   row=dict(index=idx,level=['2s','2p'][a],anchor=r0,mean_eV=float(t*m[a]),var_eV2=float(t*t*v[a]),laws=[])
   for lo in [0.,m[a]/2]:
    en,w=atoms(m[a],v[a],lo);assert abs(w@en-m[a])<1e-13 and abs(w@((en-m[a])**2)-v[a])<1e-13
    points=[]
    for r in [.99,1.,1.0001,1.01,1.1,1.5,2.]:
     rat,mm=reweight(r0,r,en,w);p=dict(ratio=r,alpha_relative=rat,mean_eV=float(t*mm))
     if r<=1:
      ll,ll1,ll2,_=logs(table,t,r);p['alpha_rel_error']=float(rat/np.exp(ll[a]-l[a])-1);p['mean_error_eV']=float(t*(mm-summarize(r,ll1,ll2)[0][a]))
     points.append(p)
    row['laws'].append(dict(energies_eV=(t*en).tolist(),prob=w.tolist(),predictions=points))
   continuation.append(row)
 arr=np.array(results);jp=np.array(jumps);J=np.array([[0.,2.,1.,.4],[2.,0.,3.,.2],[1.,3.,0.,1.],[.4,.2,1.,0.]])
 heat=[dict(ratio=r,arbitrary_units=return_heat([0.,.2,1.,3.],J,r)) for r in [.1,.8,.99,1.,1.01,1.2,2.]]
 assert all(p['arbitrary_units']>=0 for p in heat if p['ratio']<=1) and all(p['arbitrary_units']<0 for p in heat if p['ratio']>1)
 assert parity<1e-11 and fd<1e-5,(parity,fd)
 np.savez_compressed(D/'C2_MOMENTS.npz',values=arr,knot_jumps=jp)
 out=dict(scope='canonical Oct2012 log-cubic alpha, fixed Tr Maxwellian positive-capture conditional theorem; finite derivative audit not microscopic cross-section reconstruction; return witness synthetic reversible kernel',tested_pairs=len(arr),scalar_channels=2*len(arr),mean_negative=int((arr[:,-4:-2]<0).sum()),variance_negative=int((arr[:,-2:]<0).sum()),min_mean_theta=float(arr[:,-4:-2].min()),min_variance_theta2=float(arr[:,-2:].min()),violations=viol,provider_parity=parity,finite_diff_max=fd,knot_pairs=len(jp),max_knot_mean_jump_theta=float(np.max(abs(jp[:,2:4]))),max_knot_variance_jump_theta2=float(np.max(abs(jp[:,4:]))),actual_history=cases,conditional_continuation=continuation,return_kernel_witness=heat,rate_hashes=dict(table.source_hashes),seconds=time.monotonic()-t0)
 (D/'C2_RESULT.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n');print(json.dumps({k:v for k,v in out.items() if k not in ['violations','conditional_continuation']},indent=2),flush=True)
if __name__=='__main__':main()
