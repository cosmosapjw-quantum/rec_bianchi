import numpy as np
from weighted import select
from reservoir import schur_step
t=np.arange(128,dtype=float);a=np.exp(t[:,None]/np.array([100.,50.,200.]))
for c in [5,9,17,33]:
 seen=[]
 def get(i):
  assert not seen or i>seen[-1]
  seen.append(i);return a[i].copy()
 ids,v=select(t,c,get,np.array([1.,0.,2.]))
 assert len(ids)==c and list(ids)==seen and ids[0]==0 and ids[-1]==127
 assert np.array_equal(v,a[ids])
C=np.array([[1.,2.],[3.,4.]]);pi=np.array([2.,3.]);po=np.array([4.,5.]);a=np.array([1.,2.]);b=np.array([3.,4.]);dt=.1
x,y=schur_step(C,pi,po,dt,a,b)
M=np.block([[np.diag(pi+dt*C.sum(1)),-dt*C],[-dt*C.T,np.diag(po+dt*C.sum(0))]])
assert np.allclose(np.r_[x,y],np.linalg.solve(M,np.r_[pi*a,po*b]),rtol=1e-13,atol=1e-14)
assert abs(pi@x+po@y-pi@a-po@b)<1e-12
print('weighted callback and Schur tests passed')
