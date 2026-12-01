import numpy as np
from tangent_math import implicit
J=np.array([[2.,-.1],[.2,1.5]]);r=np.array([0.,.3])
v=implicit(J,r)
assert np.max(abs(J@v+r))<1e-15
print('implicit tangent identity passed')
