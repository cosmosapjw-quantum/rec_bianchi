import numpy as np
from response_math import block_response,retarded_linear
A=np.array([[2.,.2],[.1,1.5]]);B=np.array([[.4,.6],[.2,-.1]])
d=block_response(A,B);assert np.max(abs(A@d-B))<1e-14
assert abs(retarded_linear(1.,.4,2.)-.8)<1e-14
print('native block and linear retarded map regression passed')
