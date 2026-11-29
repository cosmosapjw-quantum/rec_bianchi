"""Capacity parameter tangent on actual C4Y prescribed history; not new microphysics."""
from pathlib import Path
import sys,json,hashlib
import numpy as np
from scipy.integrate import solve_ivp
from scipy.interpolate import PchipInterpolator,CubicSpline
D=Path(__file__).resolve().parent;Y=D.parent/'r118c4y_physical_owner';sys.path.insert(0,str(D.parent/'r118c4w_constraint_h'))
from finite_h import context,p
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 c=context(128);a=np.load(Y/'reservoir.npz');b=np.load(Y/'PHYSICAL2.npz');m=json.loads((Y/'reservoir.json').read_text())
 u=a['u'];x=PchipInterpolator(u,a['y'][:,0]);xp=x.derivative();H=CubicSpline(b['u'],b['base_h']);T0=a['y'][0,1];B0=a['Tb'][0];C=m['Cb'];sigma=m['sigma_eff_m2'];H0=2.1842852410855023e-18;factor=1.5*1.380649e-23*3000/1.602176634e-19
 def rhs(t,z,r,tangent):
  cg=1+c.model.f_he+x(t);g=z[0]/cg;B=2*z[1]/(C+np.sqrt(C*C+2*C*r*z[1]));tr=c.model.tcmb0_K*np.exp(-t)/3000;nh=c.model.cosmology(np.expm1(-t))[1];h=H0*H(t);lam=nh*299792458.*sigma/h;beta=p.COMPTON_GAMMA_PER_T4_S_INV_K4*(tr*3000)**4/h*x(t)/cg
  comp=cg*beta*(tr-g);ex=lam*cg*(g-B);adg=2*z[0];adb=2*C*B;chem=xp(t)*g
  f=np.array([comp-ex-adg+chem,ex-adb,comp,ex,adg,adb,chem,lam*cg*(g-B)**2/(g*B)])
  if not tangent:return f
  dg=z[8]/cg;dB=(z[9]/C-.5*B*B)/(1+r*B);dc=-cg*beta*dg;de=lam*cg*(dg-dB);da=2*z[8];db=2*C*dB;dch=xp(t)*dg
  ds=lam*cg*(2*(g-B)*(dg-dB)/(g*B)-(g-B)**2*(dg*B+g*dB)/(g*B)**2)
  return np.r_[f,dc-de-da+dch,de-db,dc,de,da,db,dch,ds]
 def run(r,method,tangent=False):
  ini=np.r_[(1+c.model.f_he+x(u[0]))*T0,C*(B0+.5*r*B0**2),np.zeros(6)]
  if tangent:ini=np.r_[ini,0.,.5*C*B0**2,np.zeros(6)]
  sol=solve_ivp(lambda t,z:rhs(t,z,r,tangent),(u[0],u[-1]),ini,t_eval=u,method=method,rtol=2e-11,atol=2e-13,max_step=float(np.max(np.diff(u))))
  assert sol.success;z=sol.y.T;cg=1+c.model.f_he+x(u);g=z[:,0]/cg;B=2*z[:,1]/(C+np.sqrt(C*C+2*C*r*z[:,1]));res=z[:,0]+z[:,1]-ini[:2].sum()-z[:,2]+z[:,4]+z[:,5]-z[:,6]
  assert min(g.min(),B.min())>0 and np.max(abs(res))<1e-9
  obs=np.c_[g,B,z[:,3]*factor]
  if not tangent:return obs
  dr=z[:,8]+z[:,9]-ini[8:10].sum()-z[:,10]+z[:,12]+z[:,13]-z[:,14]
  tang=np.c_[z[:,8]/cg,(z[:,9]/C-.5*B*B)/(1+r*B),z[:,11]*factor]
  assert np.max(abs(dr))<1e-9
  return obs,tang,dict(energy_res=float(np.max(abs(res))*factor),tangent_energy_res=float(np.max(abs(dr))*factor),entropy=float(z[-1,7]),entropy_tangent=float(z[-1,15]),nfev=sol.nfev)
 r=1.;o,j,m1=run(r,'DOP853',True);o2,j2,m2=run(r,'Radau',True);scale=np.max(abs(j),axis=0);err=float(np.max(abs(j-j2)/scale));assert err<1e-6
 rows=[]
 for e in [1e-2,1e-4,1e-6]:
  fd=(run(r+e,'DOP853')-run(r-e,'DOP853'))/(2*e);rows.append(dict(eps=e,relative=float(np.max(abs(fd-j)/scale))))
 assert rows[1]['relative']<1e-5
 np.savez_compressed(D/'RESPONSE.npz',u=u,obs=o,tangent=j,radau=j2)
 out=dict(r=r,terminal=o[-1].tolist(),terminal_tangent=j[-1].tolist(),solver_relative=err,fd=rows,DOP853=m1,Radau=m2,input=sha(Y/'reservoir.npz'),geometry=sha(Y/'PHYSICAL2.npz'),scope='fixed x/H; independent controlled capacity parameter sensitivity')
 (D/'RESPONSE.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
if __name__=='__main__':main()
