import numpy as np
from dynamics import force_stock
r0=np.array([2.,4.]);r1=np.array([1.,3.]);v=r0+np.array([.2,-.3]);s=np.array([.5,.25])
assert np.allclose(force_stock(r0,r0,r1,'turnover',s),r1)
assert np.allclose(force_stock(v,r0,r1,'additive'),force_stock(v,r0,r1,'multiplicative'))
assert not np.allclose(force_stock(v,r0,r1,'turnover',s),force_stock(v,r0,r1,'additive'))
assert np.all(force_stock(v,r0,r1,'turnover',s)>0)
print('turnover positivity and exact calibration check passed')
