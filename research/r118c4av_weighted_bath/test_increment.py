import numpy as np
from reservoir import increment_step,factor
C=np.array([[1.,.4],[.2,1.3]])*1e-12
pi=np.array([.4,.7]);po=np.array([.8,.5])*1e3
a0=np.array([1.,2.]);b0=np.array([3.,4.]);dt=1e-3
X=dt*C
F0=C*(b0[None,:]-a0[:,None])
di,X,F=factor(C,pi,po,dt)
da,db=increment_step(pi,po,dt,np.zeros(2),np.zeros(2),F0,(di,X,F))
assert abs(pi@da+po@db)<1e-29
M=np.block([[np.diag(di),-X],[-X.T,np.diag(po+dt*C.sum(0))]])
full=np.linalg.solve(M,np.r_[dt*F0.sum(1),-dt*F0.sum(0)])
assert np.max(abs(np.r_[da,db]-full))<1e-28
assert np.all(a0+da>0) and np.all(b0+db>0)
print('increment Schur parity and tiny stock transfer passed')
