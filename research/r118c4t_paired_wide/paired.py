"""Stable full-node paired thermal difference with separate root increments."""
from pathlib import Path
import numpy as np,json,hashlib,sys
D=Path(__file__).resolve().parent;P=D.parent;S=P/'r118c4s_wide_atomic';Q=P/'r118c4q_full_gas_diffusion'
from full import context,p
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 z=np.load(D/'FULL_FD_0.npz');m=np.load(D/'FULL_FD_-2e-05.npz');r=np.load(Q/'COMPOSED.npz');a=np.load(S/'FULL_FD_0.npz');b=np.load(S/'FULL_FD_-2e-05.npz');assert len(z['u'])==1774 and np.array_equal(z['u'],m['u']) and np.array_equal(z['u'],r['u'])
 assert all(np.array_equal(z[k],a[k]) and np.array_equal(m[k],b[k]) for k in a.files)
 ld=np.longdouble;u=z['u'];ep=ld('2e-5');y=z['y'].astype(ld);d0=m['increments'].astype(ld)-z['increments'].astype(ld);dx=np.r_[ld(0),np.cumsum(d0,dtype=ld)];raw=m['y'][:,0].astype(ld)-y[:,0]
 c=context(128);B=ld(1+c.model.f_he);H0=ld('2.1842852410855023e-18')
 def thermal(v):
  dT=np.zeros(len(u),dtype=ld);rs=[]
  for i in range(1,len(u)):
   h=ld(u[i])-ld(u[i-1]);mid=(u[i]+u[i-1])/2;Tgamma=ld(c.model.tcmb0_K)*np.exp(-ld(mid))/3000;HH=ld(np.interp(mid,c.ge,c.g['h']))*H0;A=ld(p.COMPTON_GAMMA_PER_T4_S_INV_K4)*(Tgamma*3000)**4/HH
   x=(y[i-1,0]+y[i,0])/2;d=(v[i-1]+v[i])/2;b0=A*x/(B+x);db=A*B*d/((B+x+d)*(B+x));b1=b0+db;T=(y[i-1,1]+y[i,1])/2
   dT[i]=((1-h*(2+b1)/2)*dT[i-1]+h*db*(Tgamma-T))/(1+h*(2+b1)/2)
   res=(dT[i]-dT[i-1])+h*(2+b1)*(dT[i]+dT[i-1])/2-h*db*(Tgamma-T);rs.append(float(abs(res)))
  return dT,max(rs)
 ref=r['dy'][:,1,:].astype(ld);T,rs=thermal(dx);Tr,rr=thermal(raw);Ta,ra=thermal(ep*ref[:,0]);fd=np.stack([dx,T],axis=1)/ep;fdraw=np.stack([raw,Tr],axis=1)/ep;err=fd-ref
 rows=dict(steps=len(u)-1,eps=-float(ep),raw_x_gap=float(np.max(abs(fdraw[:,0]-ref[:,0]))),increment_x_gap=float(np.max(abs(err[:,0]))),increment_x_terminal=float(fd[-1,0]),analytic_x_terminal=float(ref[-1,0]),increment_temperature_peak=float(np.max(abs(fd[:,1]))),increment_temperature_terminal=float(fd[-1,1]),analytic_temperature_terminal=float(ref[-1,1]),temperature_max_gap=float(np.max(abs(err[:,1]))),raw_x_conditioned_temperature_gap=float(np.max(abs(fdraw[:,1]-ref[:,1]))),analytic_x_conditioned_temperature_gap=float(np.max(abs(Ta/ep-ref[:,1]))),paired_thermal_max_residual=max(rs,rr,ra),raw_temperature_nonzero=int(np.count_nonzero(m['y'][:,1]-z['y'][:,1])),same_limiter_keys=bool(np.array_equal(z['limits'][:,:3],r['limits'][:,:3]) and np.array_equal(z['limits'][:,:3],m['limits'][:,:3])),baseline_replay_exact=True,scope='full source nonlinear increment reruns and exact conditional paired midpoint thermal recurrence; gas rate still evaluated at rounded states, not a fully independent coupled paired solve')
 assert rows['same_limiter_keys'] and rows['raw_temperature_nonzero']==0 and np.all(np.isfinite(fd))
 np.savez_compressed(D/'PAIRED.npz',u=u,increment_x=dx,raw_x=raw,fd=fd,raw_x_thermal=fdraw,analytic_x_thermal=Ta/ep,reference=ref,step_difference=d0)
 rows['sha']={str(f.relative_to(P)):sha(f) for f in [D/'FULL_FD_0.npz',D/'FULL_FD_-2e-05.npz',Q/'COMPOSED.npz']}
 (D/'PAIRED.json').write_text(json.dumps(rows,indent=2,allow_nan=False)+'\n');print(json.dumps(rows,indent=2))
if __name__=='__main__':main()
