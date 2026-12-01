"""Lightweight independent algebra checks; not production or convergence evidence."""
from pathlib import Path
import json,math,hashlib
import numpy as np
import mpmath as mp
D=Path(__file__).resolve().parent
mp.mp.dps=60
kb=mp.mpf('8.617343e-5');chi=list(map(mp.mpf,['13.598286071938324','24.587389','54.417765']));pref=mp.mpf('3.016103031869581e27')
def equilibrium(n,T,f):
 t=kb*T;rh,r1,r2=[pref*t**mp.mpf('1.5')*mp.exp(-v/t)/n for v in chi];r1*=4
 def probabilities(x):
  h=rh/(x+rh);a=r1/x;b=r2/x;den=1+a+a*b
  return h,mp.mpf(1)/den,a/den,a*b/den
 lo=mp.mpf('0');hi=1+2*f
 for _ in range(260):
  x=(lo+hi)/2;h,p0,p1,p2=probabilities(x)
  if h+f*(p1+2*p2)>x:lo=x
  else:hi=x
 x=(lo+hi)/2;h,p0,p1,p2=probabilities(x);V=h*(1-h)+f*(p0*p1+4*p0*p2+p1*p2)
 bh,b1,b2=[mp.mpf('1.5')+c/t for c in chi];AT=h*(1-h)*bh+f*(p0*p1*b1+2*p0*p2*(b1+b2)+p1*p2*b2)
 return x,[x*AT/(x+V),-x*V/(x+V),x*(p1+2*p2)/(x+V)]
eps=mp.mpf('1e-7');rows=[]
for T in [2500,4000,7000,14000,22000,50000]:
 n=mp.mpf('1e9');f=mp.mpf('.0818841622342');x,d=equilibrium(n,mp.mpf(T),f)
 fd=[(equilibrium(n,T*mp.exp(eps),f)[0]-equilibrium(n,T*mp.exp(-eps),f)[0])/(2*eps),(equilibrium(n*mp.exp(eps),T,f)[0]-equilibrium(n*mp.exp(-eps),T,f)[0])/(2*eps),(equilibrium(n,T,f+eps)[0]-equilibrium(n,T,f-eps)[0])/(2*eps)]
 errors=[float(abs(a-b)/max(abs(a),mp.mpf('1e-35'))) for a,b in zip(d,fd)];assert max(errors)<1e-9,(T,errors)
 rows.append(dict(T=T,x=float(x),derivatives=list(map(float,d)),relative_fd_errors=errors))
# Independent forward tangent propagation and reverse recurrence on a finite positive diagonal bath.
rng=np.random.default_rng(44127);N=19;m=7;p=5;dt=np.r_[0,rng.uniform(.01,.2,N-1)];C=rng.uniform(.1,1,(N,m,p));Pi=rng.uniform(.5,2,(N,m));xx=np.linspace(-2,2,m);yy=np.linspace(-4,4,p);dx=xx[:,None]-yy[None,:];loss=C.sum(2)/Pi;K=np.sum(C*dx,axis=2)/Pi;inv=1/(1+dt[:,None]*loss);a=rng.uniform(.5,1.5,(N,p));pert=rng.normal(0,.01,(N,p));n0=rng.uniform(.1,.5,m)
def run(A):
 n=n0.copy();J=0.
 for i in range(1,N):
  n=(n+dt[i]*(C[i]@A[i]))*inv[i];J+=dt[i]*(np.sum(dx*C[i]*A[i])-K[i]@n)
 return J,n
lam=np.zeros_like(loss)
for i in range(N-1,0,-1):lam[i]=-dt[i]*K[i]+(inv[i+1]*lam[i+1] if i<N-1 else 0.)
omega=np.zeros_like(a)
for i in range(1,N):omega[i]=dt[i]*(np.sum(dx*C[i],axis=0)+(inv[i]*lam[i])@C[i])
J,_=run(a);JP,_=run(a+pert);pred=float(np.sum(omega*pert));defect=abs(JP-J-pred);assert defect<1e-13
# Pure-H cosmological limit equals HyRec Appendix D Eq137 after substituting s=x^2/(1-x).
xs=np.array([1e-8,.01,.3,.9,1-1e-8]);b=17.;s=xs**2/(1-xs)
ours=xs*(1-xs)*(3-b)/(2-xs);reference=-(b-3)*xs**2/(2*xs+s)
assert np.max(abs(ours-reference))<3e-15
out=dict(saha_fd=rows,max_saha_fd=max(max(v['relative_fd_errors']) for v in rows),source_adjoint_defect=defect,source_perturbation=pred,pure_H_cosmological_max=float(np.max(abs(ours-reference))),mpmath_dps=60,seed=44127,scope='finite algebra/limiting-case check; no physical kernel or native replay assertion')
(D/'THEORY_CHECK.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
