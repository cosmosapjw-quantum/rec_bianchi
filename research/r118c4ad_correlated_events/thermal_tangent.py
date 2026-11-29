"""Exact discrete thermal midpoint tangent along actual live retarded HII histories.
HII tangent supplied by measured central live history differences, not an independent analytic atomic tangent.
"""
from pathlib import Path
import importlib.util,sys,json,hashlib
import numpy as np
from scipy.interpolate import CubicSpline
D=Path(__file__).resolve().parent;P=D.parent;Y=P/'r118c4ac_wing_replacement'
sp=importlib.util.spec_from_file_location('c4ac_reservoir',Y/'reservoir.py');r=importlib.util.module_from_spec(sp);sys.modules[sp.name]=r;sp.loader.exec_module(r)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def tangent(T,B,dT,dB,rg,C0,Cg,dCg,b,db,lam,h,Tr0,Tr1,nsub):
 U=C0*B*(1+.5*rg*B);dU=C0*((1+rg*B)*dB+.5*B*B)
 L=np.zeros(5);dL=np.zeros(5);dt=h/nsub
 for j in range(nsub):
  Tr=Tr0+(Tr1-Tr0)*(j+.5)/nsub
  den=1+.5*dt*(b+2+lam);dden=.5*dt*db
  t0=(T+.5*dt*b*Tr)/den;dt0=(dT+.5*dt*db*Tr-t0*dden)/den
  theta=.5*dt*lam/den;dtheta=-theta*dden/den
  K=U+.5*dt*lam*Cg*t0;dK=dU+.5*dt*lam*(dCg*t0+Cg*dt0)
  A=C0+.5*dt*(lam*Cg*(1-theta)+2*C0);dA=.5*dt*lam*(dCg*(1-theta)-Cg*dtheta)
  Bm=2*K/(A+np.sqrt(A*A+2*rg*C0*K));dBm=(dK-dA*Bm-.5*C0*Bm**2)/(A+rg*C0*Bm)
  Tm=t0+theta*Bm;dTm=dt0+dtheta*Bm+theta*dBm
  comp=dt*b*(Tr-Tm);dc=dt*(db*(Tr-Tm)-b*dTm)
  ad=2*dt*Tm;da=2*dt*dTm
  ex=dt*lam*(Tm-Bm);de=dt*lam*(dTm-dBm)
  bad=2*dt*C0*Bm;dba=2*dt*C0*dBm
  T+=comp-ad-ex;dT+=dc-da-de
  U+=Cg*ex-bad;dU+=dCg*ex+Cg*de-dba
  B=2*U/(C0+np.sqrt(C0*C0+2*rg*C0*U));dB=(dU/C0-.5*B*B)/(1+rg*B)
  L+=[comp,ad,ex,bad,Cg*ex];dL+=[dc,da,de,dba,dCg*ex+Cg*de]
 return T,B,dT,dB,L,dL
def main():
 r.D=D
 # Use exact same prior live owner; reproduce base r=1 on both thermal subdivisions.
 for n in [8,16]:r.run(1.,n)
 c=r.context(128);phys=P/'r118c4z_spectral_split/JOINED.npz';z=np.load(phys);u=z['u'];hh=CubicSpline(u,np.log(z['base_h']));H=lambda t:np.exp(hh(t))*2.1842852410855023e-18;Tr=lambda t:c.model.tcmb0_K*np.exp(-t)/3000
 ref=P/'r118c4h_goal_adjoint/goal_q3_128_-0.5.npz';v=np.load(ref);x0=v['rows'][0,1];C0=5*(1+c.model.f_he+x0);nh0=c.model.cosmology(np.expm1(-u[0]))[1]
 b0=r.p.COMPTON_GAMMA_PER_T4_S_INV_K4*(Tr(u[0])*3000)**4/H(u[0])*x0/(1+c.model.f_he+x0);sigma=6.5*b0*H(u[0])/(299792458.*nh0)
 rows=[];arr={}
 for n,ep in [(8,.01),(8,.001),(16,.001)]:
  base=np.load(D/f'r1_n{n}.npz');lo=Y/f'r{1-ep:g}_n{n}.npz';hi=Y/f'r{1+ep:g}_n{n}.npz';a=np.load(lo);b=np.load(hi);t=base['u'];assert np.array_equal(t,a['u']) and np.array_equal(t,b['u'])
  X=base['y'][:,0];dX=(b['y'][:,0]-a['y'][:,0])/(2*ep)
  fd=np.c_[(b['y'][:,1]-a['y'][:,1])/(2*ep),(b['Tb']-a['Tb'])/(2*ep)]
  T=base['y'][0,1];B=base['Tb'][0];dT=dB=0.;out=[[dT,dB]];state=[[T,B]];ledge=[];dexchange=0.
  for i,(l,h) in enumerate(zip(t[:-1],t[1:]),1):
   mid=(l+h)/2;xm=(X[i-1]+X[i])/2;dxm=(dX[i-1]+dX[i])/2;Cg=1+c.model.f_he+xm;bta=r.p.COMPTON_GAMMA_PER_T4_S_INV_K4*(Tr(mid)*3000)**4/H(mid)*xm/Cg
   dbta=bta*dxm*(1/xm-1/Cg);nh=c.model.cosmology(np.expm1(-mid))[1];lam=nh*299792458.*sigma/H(mid)
   g0=(1+c.model.f_he+X[i-1])*T;dg0=(1+c.model.f_he+X[i-1])*dT+dX[i-1]*T;U0=C0*(B+.5*B*B);dU0=C0*((1+B)*dB+.5*B*B)
   oldT=T;oldDT=dT;T,B,dT,dB,L,dL=tangent(T,B,dT,dB,1.,C0,Cg,dxm,bta,dbta,lam,h-l,Tr(l),Tr(h),n)
   dg1=(1+c.model.f_he+X[i])*dT+dX[i]*T;dU1=C0*((1+B)*dB+.5*B*B)
   chem=(oldT+T)/2*(dX[i]-dX[i-1])+(oldDT+dT)/2*(X[i]-X[i-1])
   rr=dg1+dU1-dg0-dU0-dxm*(L[0]-L[1])-Cg*(dL[0]-dL[1])-chem+dL[3]
   factor=1.5*r.KB*3000/r.EV;ledge.append(rr*factor);dexchange+=factor*dL[4]
   out.append([dT,dB]);state.append([T,B])
  out=np.array(out);state=np.array(state);expected=np.c_[base['y'][:,1],base['Tb']]
  err=np.max(abs(state-expected),axis=0);dif=np.max(abs(out-fd),axis=0)
  assert max(err)<1e-12 and max(abs(np.array(ledge)))<1e-12 and max(dif)<1e-4,(err,dif)
  tag=f'n{n}_ep{ep:g}';arr[tag+'_tangent']=out;arr[tag+'_fd']=fd;arr[tag+'_dX']=dX;arr[tag+'_ledger']=np.array(ledge)
  row=dict(nsub=n,epsilon=ep,primal_max_abs=err.tolist(),max_abs_vs_live_fd=dif.tolist(),terminal_tangent=out[-1].tolist(),terminal_fd=fd[-1].tolist(),energy_tangent_ledger_max_eV_H=float(max(abs(np.array(ledge)))),exchange_tangent_eV_H=dexchange,lo_sha=sha(lo),hi_sha=sha(hi));rows.append(row);print(row,flush=True)
 (D/'THERMAL_TANGENT.json').write_text(json.dumps(dict(rows=rows,source_sha=sha(Y/'reservoir.py'),geometry_sha=sha(phys),scope='exact derivative of actual discrete thermal midpoint update, actual live finite HII tangent input; not independent analytic retarded atomic tangent'),indent=2)+'\n');np.savez_compressed(D/'THERMAL_TANGENT.npz',**arr)
if __name__=='__main__':main()
