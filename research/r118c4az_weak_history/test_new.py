import numpy as np
from weak_math import C,moment_to_coeff,coeff_to_moment,transport,transpose
rng=np.random.default_rng(1729)
m=rng.normal(size=(3,2,3));a=moment_to_coeff(m)
assert np.max(abs(coeff_to_moment(a)-m))<1e-14
# one receiver, two donors, two rays and 3 channels; weighted coefficient map
A=rng.normal(size=(3,2,3,7));W=rng.normal(size=(2,2,3,5,7));ids=np.array([[[0,1,0],[1,0,1]],[[1,0,1],[0,1,0]]]);src=np.array([0,1,2]);z=rng.normal(size=(5,2,3))
q=transport(A,ids,W,src);bar=np.zeros_like(A);transpose(bar,ids,W,src,z)
assert abs(np.sum(q*z)-np.sum(A*bar))<1e-12
print('weak moment reconstruction and transpose passed')
