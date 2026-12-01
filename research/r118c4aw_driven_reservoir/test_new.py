import numpy as np
from dynamics import force_stock,collision_increment,frozen_delta
from scipy.linalg import expm
r=np.array([1.,3.]);q=np.array([2.,2.]);x=r+np.array([.1,.1])
for mode in ['additive','multiplicative']:
 assert np.allclose(force_stock(r,r,q,mode),q)
assert not np.allclose(force_stock(x,r,q,'additive'),force_stock(x,r,q,'multiplicative'))
C=np.array([[1.,.4],[.2,1.3]])*1e-10;p=np.array([.4,.7]);o=np.array([.8,.5])*1e3
u=p*np.array([1.,2.]);v=o*np.array([3.,4.]);dt=1e-3
da,db=collision_increment(C,p,o,u,v,dt)
assert abs(da.sum()+db.sum())<1e-25
M=np.block([[np.diag(p+dt*C.sum(1)),-dt*C],[-dt*C.T,np.diag(o+dt*C.sum(0))]])
f=dt*C*(v[None,:]/o[None,:]-u[:,None]/p[:,None]);d=np.linalg.solve(M,np.r_[f.sum(1),-f.sum(0)])*np.r_[p,o]
assert np.max(abs(np.r_[da,db]-d))<1e-24
L=np.array([[-2.,1.],[2.,-1.]]);n=np.array([.2,1.])
assert np.max(abs(frozen_delta(L,n,.4)-(expm(L*.4)@n-n)))<1e-14
print('reference-matched maps, small transfer and frozen exp regression passed')
