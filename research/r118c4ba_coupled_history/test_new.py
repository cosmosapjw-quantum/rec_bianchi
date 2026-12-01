import numpy as np
from coupled_math import schur,active_jac
v=np.array([.2,.4]);w=np.array([.1,-.1]);yp,dx=schur(v,w,.3,1.2)
assert abs(dx-.25)<1e-15 and np.allclose(yp,v+.25*w)
C=np.array([[1.,0.,0.],[-3.,6.,0.],[5.,-30.,30.]])
J=active_jac(C,np.array([1.,-1.,1.]),np.array([1.,0.,0.]),1e-10)
assert J.shape==(7,3) and np.allclose(J[:3],C)
assert np.allclose(J[4],(-np.array([1.,-1.,1.])+1e-10*np.array([1.,0.,0.]))@C)
print('coupled Schur and active polynomial tangent passed')
