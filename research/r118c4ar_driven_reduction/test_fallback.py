import numpy as np,unittest
from driven import endpoint_lift,guard
class Test(unittest.TestCase):
 def test_exact_fallback(self):
  x=np.array([0.,.5,1.,2.,3.,4.]);groups=[np.arange(3),np.arange(3,6)]
  y=np.array([.01,.99,.6,.4]);n=endpoint_lift(y,groups,len(x))
  assert np.all(n>=0) and abs(n.sum()-y.sum())<1e-15
  assert abs(n@x-y@x[[0,2,3,5]])<1e-15
  G=np.array([[[1.5,-.5],[-.5,1.5]],[[1.5,-.5],[-.5,1.5]]])
  assert not guard(y,G) and guard(np.array([.5,.5,.5,.5]),G)
if __name__=='__main__':unittest.main()
