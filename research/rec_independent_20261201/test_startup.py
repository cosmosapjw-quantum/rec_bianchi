import numpy as np
from startup import split_clock, residual_metrics
def test():
 u=np.array([-7.,-6.999,-6.98]);q=split_clock(u,4)
 assert q[0]==u[0] and q[4]==u[1] and np.array_equal(q[4:],u[1:])
 assert np.all(np.diff(q)>0)
 assert np.max(abs(np.diff(q[:5])-(u[1]-u[0])/4))<1e-15
 b=np.array([3.,-3.]);co=np.array([2.,-2.]);ad=np.array([1.,0.]);at=np.array([0.,-1.])
 r=residual_metrics(b,co,ad,at)
 assert r['max_rel']==0. and r['sum_abs']==0.
 print('PASS split endpoints and physical residual identity')
if __name__=='__main__':test()
