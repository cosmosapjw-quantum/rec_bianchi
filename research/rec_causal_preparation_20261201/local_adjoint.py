"""Conditional reverse adjoint of actual gas/thermal/central-spectrum steps.
The accepted short receiving window is strictly shorter than every retarded
post-preparation delay. Thus outgoing history is not a future input within
this window; external prehistory is fixed. It is not a whole-history adjoint.
"""
import inspect,textwrap,sys,math,json,time
from pathlib import Path
import numpy as np
from scipy.linalg import lu_solve
from scipy.special import hyp1f1
from scipy.constants import h,k,e
import causal_preparation as m
import extend
D=Path(__file__).resolve().parent

def instrument(p):
 s=textwrap.dedent(inspect.getsource(m.HotProblem.live_block));key='return dict(y=y,O=O/FS,';assert s.count(key)==1
 s=s.replace(key,'return dict(debug=dict(M=M,LU=LU,V=V,blocks=blocks,C=C,pi=pi,d=d,ix=ix,dt=dt),y=y,O=O/FS,');ns=dict(m.HotProblem.live_block.__globals__);exec(compile(s,'exact_live_block_with_diagnostics','exec'),ns);fn=ns['live_block'];return lambda *args:fn(p,*args)

def B(v,ix):
 q=v.copy();q[ix]=math.fsum(v);return q

def BT(v,ix):
 q=v.copy();q[ix]=0.;return q+v[ix]

def linearize(p,block,i,qp,qn,yp,A,s):
 l,r=p.he[i-1:i+1];dt=r-l;J=np.einsum('kjm,mrc->kjrc',p.m0.L,p.moments(i,A));mode='capture'
 def eval(qp,qn,y):return block(i,*[qp[0],qn[0],qp[1],qn[1]],J,y,A,mode)
 def res(z):return np.array([z['res'],z['thermal']['Rtheta']])
 z=eval(qp,qn,yp);d=z['debug'];V=d['V'];LU=d['LU'];ix=d['ix'];y=z['y'];f=z['f'];
 # Radiation contribution to gas residual and capture energy: affine in f.
 # Centered probes of the 9-dimensional affine operator only; no nonlinear solve.
 def gkin(v):
  g=0.;K=0.
  for j,(end,fac) in enumerate(d['blocks']):
   _,gf,_,_,rv,*_=end(v);g+=gf;kk,_=p.z.stage_kinetic(p.ctx.model.table,fac[0],p.m0.mass[0,j],rv);K+=kk
  return np.array([g,K])
 scale=max(np.linalg.norm(f),1.);cols=[]
 for j in range(9):
  v=np.zeros(9);v[j]=scale;cols.append((gkin(f+v)-gkin(f-v))/(2*scale))
 GK=np.array(cols).T@V
 rec=(p.x[:,None]-p.x[None,:])*d['C'];E=dt*h*d['d']/e*p.scale*rec.sum(0)/d['pi'];KT=1.5*k*3000/e;cg=1+p.ctx.model.f_he+(qp[0]+qn[0])/2;v0=dt*hyp1f1(1,2,-z['thermal']['lambda_dt']);G=s*np.vstack([-dt*GK[0],v0/(KT*cg*dt)*(E-dt*GK[1])])
 # Partial q derivatives at fixed previous spectrum and incoming history.
 def qjac(hx,ht):
  rr=[];yy=[]
  for j,hh in enumerate([hx,ht,hx,ht]):
   a=np.r_[qp,qn];dv=np.zeros(4);dv[j]=hh;plus=a+dv;minus=a-dv
   v1=eval(plus[:2],plus[2:],yp);v0=eval(minus[:2],minus[2:],yp);rr.append((res(v1)-res(v0))/(2*hh));yy.append((v1['y']-v0['y'])/(2*hh*s))
  return np.array(rr).T,np.array(yy).T
 r1,y1=qjac(1e-7,1e-9);r2,y2=qjac(5e-8,5e-10)
 # Independent affine response check: direct perturbed incoming stock, no q change.
 v=yp/s;v=v/max(np.linalg.norm(v),1e-300);ep=1e-4;yp1=yp+ep*s*v;ym1=yp-ep*s*v
 a=eval(qp,qn,yp1);b=eval(qp,qn,ym1);fd=(a['y']-b['y'])/(2*ep*s);dy=lu_solve(LU,B(v,ix));fdR=(res(a)-res(b))/(2*ep);prR=G@dy
 errY=float(np.linalg.norm(fd-dy)/max(np.linalg.norm(dy),1e-300));errR=float(np.linalg.norm(fdR-prR)/max(np.linalg.norm(prR),1e-300));assert errY<2e-6 and errR<2e-5,(i,errY,errR,fdR,prR)
 meta=dict(i=i,gas_residual=float(z['res']),thermal_residual=float(z['thermal']['Rtheta']),condition=float(np.linalg.cond(r2[:,2:])),R_q_stencil_rel=float(np.linalg.norm(r2-r1)/max(np.linalg.norm(r2),1e-300)),Y_q_stencil_rel=float(np.linalg.norm(y2-y1)/max(np.linalg.norm(y2),1e-300)),stock_tangent_relative=errY,stock_residual_relative=errR)
 return dict(Rp=r2[:,:2],Rn=r2[:,2:],Yp=y2[:,:2],Yn=y2[:,2:],G=G,LU=LU,ix=ix,meta=meta,forward_y=y)

def tangent(L,dq,dy):
 z=lu_solve(L['LU'],B(dy,L['ix']));v=np.linalg.solve(L['Rn'],-L['Rp']@dq-L['G']@z);return v,L['Yp']@dq+L['Yn']@v+z

def reverse(L,lq,ly):
 a=np.linalg.solve(L['Rn'].T,lq+L['Yn'].T@ly);r=ly-L['G'].T@a
 return L['Yp'].T@ly-L['Rp'].T@a,BT(lu_solve(L['LU'],r,trans=1),L['ix'])

def main():
 start=time.monotonic();label='capacity_32_s0.0006_p1';p,src,A,n,x,t,y,geo,pre_sha=extend.prepare(label,16,1);path=D/'extend_capacity_32_16_r1/RESULT.npz';j=json.loads(path.with_suffix('.json').read_text());raw=np.load(path);assert m.sha(path)==j['raw_sha'];N=j['accepted'];assert N==13
 u0=raw['u'][0];uend=raw['u'][-1];assert np.array_equal(raw['u'],p.he[n:n+N+1]);assert np.max(p.m.t(uend))<u0;scale=max(np.linalg.norm(raw['dy'][0]),1.);A[n:n+N]=raw['history'];block=instrument(p);Ls=[];blue=[]
 for q in range(N):
  i=n+q+1;qp=np.array([raw['x'][q],raw['T_K'][q]/3000]);qn=np.array([raw['x'][q+1],raw['T_K'][q+1]/3000]);b,info=p.live_blue(i,A,1500*(qp[1]+qn[1]));assert info['max_retarded']<u0;blue.append(info['max_retarded'])
  L=linearize(p,block,i,qp,qn,raw['dy'][q],A,scale);assert np.linalg.norm(L['forward_y']-raw['dy'][q+1])/max(np.linalg.norm(raw['dy'][q+1]),1e-300)<1e-10;Ls.append(L);print('STEP',q+1,L['meta'],flush=True)
 # Goal at final accepted time: x+0.1*theta, plus scaled central stock integral.
 goalq=np.array([1.,.1]);goaly=np.ones(len(y))*.001/len(y);lq=goalq.copy();ly=goaly.copy()
 for L in Ls[::-1]:lq,ly=reverse(L,lq,ly)
 rng=np.random.default_rng(918);rows=[]
 for j0 in range(6):
  dq=rng.normal(size=2)*.01;dy=rng.normal(size=len(y));dy/=np.linalg.norm(dy);initial=float(lq@dq+ly@dy);a=dq;b=dy
  for L in Ls:a,b=tangent(L,a,b)
  final=float(goalq@a+goaly@b);err=abs(initial-final)/max(abs(initial),abs(final),1e-300);assert err<1e-8;rows.append(dict(case=j0,reverse=initial,forward=final,relative=err))
 # Nonlinear rerun for the first 8 steps, safely below the final domain boundary.
 # Perturb the whole prepared central departure multiplicatively; prehistory fixed.
 K=8;aq=goalq.copy();ay=goaly.copy()
 for L in Ls[:K][::-1]:aq,ay=reverse(L,aq,ay)
 direct=float(ay@(raw['dy'][0]/scale));fdrows=[]
 for ep in [1e-4,5e-5]:
  vals=[]
  for sign in [-1,1]:
   pp,ss,AA,nn,xx,tt,yy,_,_=extend.prepare(label,16,1);yy=yy*(1+sign*ep)
   for i in range(nn+1,nn+K+1):
    xp,tp=extend.predictor(pp,ss,i,xx,tt);v,f=m.solve_step(pp,i,xx,tt,yy,AA,'capture',xp,tp);assert v is not None,f;xx=v['x'];tt=v['theta'];yy=v['z']['y'];AA[i-1]=v['co']
   vals.append(float(goalq@np.array([xx,tt])+goaly@(yy/scale)))
  fd=(vals[1]-vals[0])/(2*ep);err=abs(fd-direct)/max(abs(fd),abs(direct),1e-300);fdrows.append(dict(eps=ep,FD=fd,reverse=direct,relative=err));print('FD',fdrows[-1],flush=True)
 assert min(r['relative'] for r in fdrows)<2e-3,fdrows
 np.savez_compressed(D/'LOCAL_ADJOINT.npz',initial_q_gradient=lq,initial_scaled_spectrum_gradient=ly,goal_q=goalq,goal_scaled_spectrum=goaly,spectrum_scale=scale)
 report=dict(scope='actual 13-step 563-state reverse of gas, thermal and central stock, fixed prepared retarded history; no outgoing post-history feedback within this strictly shorter-than-delay window; no full-history adjoint',N=N,dimensions=2+len(y),u0=float(u0),uend=float(uend),max_incoming_retarded=float(np.max(p.m.t(uend))),max_blue_retarded=float(max(blue)),source_sha=j['raw_sha'],pre_sha=pre_sha,rows=[L['meta'] for L in Ls],dot_tests=rows,nonlinear_prefix=K,nonlinear_FD=fdrows,raw_sha=m.sha(D/'LOCAL_ADJOINT.npz'),seconds=time.monotonic()-start)
 m.put(D/'LOCAL_ADJOINT.json',report);print('ADJOINT DONE',max(r['relative'] for r in rows),fdrows,flush=True)
if __name__=='__main__':main()
