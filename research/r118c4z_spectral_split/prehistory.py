"""Carry coframe and number/energy moments across the actual donor prehistory.
The prehistory is prescribed donor geometry + elastic Thomson, not autonomous
atomic feedback. The accepted physical solve is separately source-owned."""
from pathlib import Path
import numpy as np,sys,json,hashlib
from scipy.integrate import solve_ivp
from scipy.interpolate import CubicSpline
D=Path(__file__).resolve().parent;Y=D.parent/'r118c4y_physical_owner';sys.path.insert(0,str(Y))
from physical import context,OG,H0,C0,SIG
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 c=context(128);z=np.load(Y/'PHYSICAL.npz');u=z['u'];u0=c.ge[0];u1=u[0]
 G=CubicSpline(c.ge,c.g['ne']);H=CubicSpline(c.ge,c.g['h']);ts=np.linspace(u0,u1,513)
 # J,P are STF moments normalized by reference monopole, linearized in shear.
 # n=3 and n=4 have different spectral redshift source; energy monopole is
 # kept via the work law. N is exactly conserved by elastic scattering.
 def f(t,y):
  S=-.5*c.clock.S(t);gamma=C0*SIG*G(t)/(H0*H(t));F=y[:9].reshape(3,3);J3=y[9:18].reshape(3,3);P3=y[18:27].reshape(3,3);J4=y[27:36].reshape(3,3);P4=y[36:45].reshape(3,3);return np.r_[(S@F).ravel(),(3*S/15-.3*gamma*J3).ravel(),(-6*S/15-gamma*(P3+J3/5)).ravel(),(4*S/15-.3*gamma*J4).ravel(),(-8*S/15-gamma*(P4+J4/5)).ravel(),-np.sum(S*P4),0.]
 init=np.r_[np.eye(3).ravel(),np.zeros(38)];rows=[];arrays={}
 for met,rt in [('DOP853',2e-11),('Radau',2e-12)]:
  sol=solve_ivp(f,(u0,u1),init,t_eval=ts,method=met,rtol=rt,atol=rt*1e-3,max_step=.001);assert sol.success
  a=sol.y.T;F=a[:,:9].reshape(-1,3,3);r=np.exp(a[:,45]);N=np.exp(a[:,46]);P=a[:,36:45].reshape(-1,3,3);rat=r**.25/N**(1/3);assert np.max(abs(np.linalg.det(F)-1))<1e-10 and np.max(abs(N-1))==0
  rows.append(dict(method=met,nfev=sol.nfev,F_join_defect=float(np.linalg.norm(F[-1]-np.eye(3))),det_defect=float(np.max(abs(np.linalg.det(F)-1))),energy_ratio_end=float(r[-1]),number_ratio_end=float(N[-1]),T_E_over_T_N_minus1=float(np.expm1(a[-1,45]/4-a[-1,46]/3)),P4norm=float(np.linalg.norm(P[-1]))))
  arrays[met]=a
 o=dict(rows=rows,join=float(u1),start=float(u0),independent_max_abs=float(np.max(abs(arrays['Radau']-arrays['DOP853']))),scope='actual prescribed BASS donor prehistory, reduced STF Thomson and conditional number conservation; not full spectral transport or physical early gas feedback',source_sha=sha(Y/'PHYSICAL.npz'))
 assert o['independent_max_abs']<1e-9
 np.savez_compressed(D/'PREHISTORY.npz',u=ts,**arrays);(D/'PREHISTORY.json').write_text(json.dumps(o,indent=2)+'\n');print(json.dumps(o,indent=2))
if __name__=='__main__':main()
