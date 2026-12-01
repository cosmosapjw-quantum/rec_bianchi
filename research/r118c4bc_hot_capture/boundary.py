"""Constructive diagnostic after initial capture refusal; no changed acceptance or invented prehistory."""
from pathlib import Path
import json,math,time,hashlib,numpy as np
from scipy.constants import k,e
from scipy.optimize import brentq
from scipy.special import hyp1f1
from hot import HotProblem,sha,put,rel
from tangent_math import implicit
D=Path(__file__).resolve().parent
def main():
 start=time.monotonic();p=HotProblem(None,True);hist=p.hist;N=16;A=np.zeros((N,p.nr,314,7));xp=float(hist['gas_x'][0]);tp=float(hist['gas_T'][0])/3000;yp=hist['dy'][0].copy()
 J=np.einsum('kjm,mrc->kjrc',p.m0.L,p.moments(1,A))
 lo,hi=p.domain(1,tp)
 # At fixed temperature solve actual gas/photon root; energy owner does not affect gas residual at fixed T.
 def at(theta,eta):
  p.eta=eta
  def f(x):return p.live_block(1,xp,x,tp,theta,J,yp,A,'capture')
  x=brentq(lambda x:f(x)['res'],max(1e-8,xp-.002),min(1-1e-8,xp+.002),xtol=5e-15,rtol=1e-14)
  return x,f(x)
 x,z0=at(hi,0.);x1,z1=at(hi,1.);assert abs(x-x1)<1e-14 and rel(z0['y'],z1['y'])<1e-12
 R0=z0['thermal']['Rtheta'];R1=z1['thermal']['Rtheta'];eta=-R0/(R1-R0)
 assert eta>1 and R0<0 and R1<0
 _,z=at(hi,eta);assert abs(z['thermal']['Rtheta'])<1e-12
 l,r=p.he[:2];dt=r-l;Cg=1+p.ctx.model.f_he+(xp+x)/2;KT=1.5*k*3000/e
 v0=dt*float(hyp1f1(1,2,-z1['thermal']['lambda_dt']))
 derivative=-z1['kinetic']*v0/(KT*Cg*dt)
 assert abs(derivative-(R1-R0))<1e-14
 # Use a distinct diagnostic capture multiplier strictly inside the admissible branch. It is not a proposed physical owner.
 eta_test=eta*1.12
 a,fail=p.trial(1,xp,tp,yp,A,'capture',eta_test)
 assert a is not None,(eta_test,fail)
 q=np.array([a['x'],a['theta']]);assert q[1]>lo and q[1]<hi
 def residual(q,eta):
  p.eta=eta
  zz=p.live_block(1,xp,float(q[0]),tp,float(q[1]),J,yp,A,'capture')
  return np.array([zz['res'],zz['thermal']['Rtheta']])
 checks=[]
 for eps in [1e-7,5e-8]:
  M=np.column_stack([(residual(q+eps*np.eye(2)[i],eta_test)-residual(q-eps*np.eye(2)[i],eta_test))/(2*eps) for i in range(2)])
  b=(residual(q,eta_test+1e-4)-residual(q,eta_test-1e-4))/2e-4
  dv=implicit(M,b);checks.append(dict(stencil=eps,J=M.tolist(),R_eta=b.tolist(),derivative=dv.tolist(),condition=float(np.linalg.cond(M))))
 fds=[]
 for eps in [1e-3,2.5e-4]:
  a1,e1=p.trial(1,xp,tp,yp,A,'capture',eta_test-eps);a2,e2=p.trial(1,xp,tp,yp,A,'capture',eta_test+eps)
  assert a1 is not None and a2 is not None,(e1,e2)
  fd=(np.array([a2['x'],a2['theta']])-np.array([a1['x'],a1['theta']]))/(2*eps)
  fds.append(dict(eps=eps,derivative=fd.tolist(),relative=rel(fd,np.array(checks[-1]['derivative']))))
 assert max(v['relative'] for v in fds)<1e-6
 result=dict(scope='Actual step1 thermal upper-domain boundary and conditional capture multiplier; no physical calibration, no global no-go or uniqueness claim.',source_sha=sha(D/'hot.py'),initial_T_K=tp*3000,upper_T_K=hi*3000,gas_x_at_upper=x,zero_owner_Rtheta=R0,capture_Rtheta=R1,zero_owner_energy=z0['thermal']['energy'],capture_energy=z1['thermal']['energy'],kinetic_at_upper=z1['kinetic'],upper_boundary_eta=eta,upper_boundary_eta_residual=z['thermal']['Rtheta'],analytic_Rtheta_eta=derivative,required_additional_owned_energy_eV_H=(eta-1)*z1['kinetic'],test_eta=eta_test,test_x=float(q[0]),test_T_K=float(q[1]*3000),checks=checks,finite_differences=fds)
 put(D/'BOUNDARY.json',result);print('BOUNDARY',result,flush=True)
 # Actual earlier archived owner, with exact reconstructed prefix; short window is a constructive alternative after step0 refusal.
 p=HotProblem(None,True);a0,b0=886,893;A=np.zeros((b0,p.nr,314,7));active=[];maxsrc=0.;maxgas=0.
 for i in range(1,a0):
  U=p.moments(i,A);J=np.einsum('kjm,mrc->kjrc',p.m0.L,U);ff=hist['source'][i-1,9:]/p.FS
  xp,xn=hist['gas_x'][i-1:i+1];Tp,Tn=hist['gas_T'][i-1:i+1];l,r=p.he[i-1:i+1];mid=(l+r)/2;O=np.zeros((3,p.nr,314));gf=0.;F=np.zeros(9)
  for j,u in enumerate([l,mid,r]):
   f=j/2;xx=(1-f)*xp+f*xn;T=((1-f)*(Tp/3000)+f*(Tn/3000))*3000
   _,_,end,_=p.owner(u,xx,T,J[:,j],p.m0.mass[:,j]);o,g,_,fo,*_=end(ff);O+=o;gf+=g;F+=fo
  maxsrc=max(maxsrc,rel(F,hist['source'][i-1,:9]));maxgas=max(maxgas,abs(xn-xp-(r-l)*gf));co,ls,mi=p.m0.reconstruct(O,p.fr(i));A[i-1]=co;active.extend([[i,int(v[0]),int(v[1])] for v in ls])
  if i%256==0:print('EARLIER PREFIX',i,time.monotonic()-start,maxsrc,flush=True)
 assert maxsrc<1e-10 and maxgas<1e-14
 expect=hist['limits'][hist['limits'][:,0]<a0,:3].astype(int).tolist();assert active==expect
 xp=float(hist['gas_x'][a0-1]);tp=float(hist['gas_T'][a0-1])/3000;yp=hist['dy'][a0-1].copy();xs=[xp];ts=[tp];ys=[yp.copy()];rows=[];fail=None
 for i in range(a0,b0+1):
  v,fail=p.trial(i,xp,tp,yp,A,'capture')
  if v is None:print('EARLIER REFUSED',fail,flush=True);break
  z=v['z'];th=z['thermal'];xp=v['x'];tp=v['theta'];yp=z['y'];A[i-1]=v['co'];xs.append(xp);ts.append(tp);ys.append(yp.copy())
  rows.append(dict(step=i,x=xp,T_K=tp*3000,Tr_K=p.Tr0*np.exp(-p.he[i]),thermal=th,kinetic=z['kinetic'],gas_residual=z['res'],min_stock=z['minimum'],number_ledger=z['number_ledger'],energy_ledger=z['energy_ledger'],blue=z['blue'],limiter_cells=len(v['limits'])))
  print('EARLIER ROOT',i,xp,tp*3000,th['energy'],flush=True)
 np.savez_compressed(D/'EARLIER.npz',x=np.array(xs),T_K=3000*np.array(ts),dy=np.array(ys),history=A[a0-1:a0-1+len(rows)])
 out=dict(scope='Actual archived accepted-input prefix and earlier same-owner live effective capture branch, fixed external geometry; not initial step0 continuation.',window=[a0,b0],prefix_steps=a0-1,max_source_relative=maxsrc,max_gas_residual=maxgas,active=active,steps=len(rows),status='COMPLETE' if len(rows)==b0-a0+1 else 'REFUSED',rows=rows,refusal=fail,raw_sha=sha(D/'EARLIER.npz'),archive_sha=sha(p.archive),seconds=time.monotonic()-start)
 put(D/'EARLIER.json',out);print('EARLIER DONE',out['status'],out['steps'],flush=True)
if __name__=='__main__':main()
