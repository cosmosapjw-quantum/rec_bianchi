"""Controlled variable capacity with energy variables and separate pressure EOS.
Actual REC C4Y x(u), H(u), nH(u); no claim of new microscopic sector."""
from pathlib import Path
import sys,json,hashlib
import numpy as np
from scipy.integrate import solve_ivp
from scipy.interpolate import PchipInterpolator,CubicSpline
D=Path(__file__).resolve().parent;Y=D.parent/'r118c4y_physical_owner';sys.path.insert(0,str(D.parent/'r118c4w_constraint_h'))
from finite_h import context,p
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 c=context(128);a=np.load(Y/'reservoir.npz');b=np.load(Y/'PHYSICAL2.npz');meta=json.loads((Y/'reservoir.json').read_text());u=a['u'];x=PchipInterpolator(u,a['y'][:,0]);H=CubicSpline(b['u'],b['base_h']);T0=a['y'][0,1];Tb0=a['Tb'][0];C0=meta['Cb'];sigma=meta['sigma_eff_m2'];H0=2.1842852410855023e-18;factor=1.5*1.380649e-23*3000/1.602176634e-19
 rows=[];arrays={}
 for C1 in [0.,C0,5*C0]:
  def temp(e):return e/C0 if C1==0 else 2*e/(C0+np.sqrt(C0*C0+2*C1*e))
  def vals(t,y):
   cg=1+c.model.f_he+x(t);g=y[0]/cg;B=temp(y[1]);tr=c.model.tcmb0_K*np.exp(-t)/3000;nh=c.model.cosmology(np.expm1(-t))[1];h=H0*H(t);lam=nh*299792458.*sigma/h;beta=p.COMPTON_GAMMA_PER_T4_S_INV_K4*(tr*3000)**4/h*x(t)/cg
   comp=cg*beta*(tr-g);ex=lam*cg*(g-B);adg=2*y[0];adb=2*C0*B;chem=x.derivative()(t)*g
   return g,B,comp,ex,adg,adb,chem,lam*cg*(g-B)**2/(g*B)
  def rhs(t,y):
   g,B,comp,ex,adg,adb,chem,entropy=vals(t,y);return [comp-ex-adg+chem,ex-adb,comp,ex,adg,adb,chem,entropy]
  ini=np.r_[(1+c.model.f_he+x(u[0]))*T0,C0*Tb0+.5*C1*Tb0**2,np.zeros(6)]
  sols=[]
  for m in ['DOP853','Radau']:
   s=solve_ivp(rhs,(u[0],u[-1]),ini,t_eval=u,rtol=2e-10,atol=1e-12,method=m,max_step=float(np.min(np.diff(u))));assert s.success
   y=s.y.T;tempairs=np.array([vals(t,v)[:2] for t,v in zip(u,y)]);ledger=y[:,:2].sum(axis=1)-ini[:2].sum()-y[:,2]+y[:,4]+y[:,5]-y[:,6]
   assert tempairs.min()>0 and np.min(y[:,7])>=-1e-12 and np.max(abs(ledger))<1e-9
   rows.append(dict(C1_over_C0=C1/C0,method=m,nfev=s.nfev,min_T=float(tempairs.min()),final_T=tempairs[-1].tolist(),total_energy_res_eV_H=float(np.max(abs(ledger))*factor),integrated_entropy=float(y[-1,7]),final_exchange_eV_H=float(factor*y[-1,3]),max_heat_capacity=float(C0+C1*tempairs[:,1].max())))
   arrays[f'{C1/C0}_{m}']=y;sols.append(y)
  rows[-1]['solver_max_abs']=float(np.max(abs(sols[0]-sols[1])))
 np.savez_compressed(D/'CAPACITY.npz',u=u,**arrays);o=dict(rows=rows,source_sha=sha(Y/'reservoir.npz'),physical_sha=sha(Y/'PHYSICAL2.npz'),scope='controlled variable capacity E_b=C0*T+.5*C1*T^2, pressure from translational term only; actual prescribed x(u) and H(u); no live chemical feedback');(D/'CAPACITY.json').write_text(json.dumps(o,indent=2)+'\n');print(json.dumps(o,indent=2))
if __name__=='__main__':main()
