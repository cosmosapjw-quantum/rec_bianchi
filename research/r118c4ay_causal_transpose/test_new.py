import numpy as np
from causal_math import donors,gather,scatter
t=np.array([0.,1.,2.,3.]);q=np.array([[.25,.8],[1.25,-.1]])
j,w=donors(t,q,3,True)
assert (j<3).all() and (w>=0).all()
assert np.allclose(w.sum(-1),[[1,1],[1,0]])
x=np.arange(4*2*3,dtype=float).reshape(4,2,3)
src=np.array([0,2]);z=np.array([[.3,-.2],[.4,.1]])
out=gather(x,j,w,src);bar=np.zeros_like(x);scatter(bar,j,w,src,z)
assert abs(np.sum(out*z)-np.sum(x*bar))<1e-13
print('strict causal interpolation and transpose passed')
