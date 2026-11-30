import numpy as np,unittest
from reduced import build
class Test(unittest.TestCase):
 def test_conservation(self):
  x=np.array([0.,.4,1.,2.,2.4,3.]);p=np.arange(1.,7.);C=np.ones((3,3));g=[np.arange(3),np.arange(3,6)]
  r=build(x,p,C,3,g);H=r['H'];L=r['L'];X=r['X'];q=r['p']
  assert np.all(H>=0) and np.max(abs(H@X-x))<1e-14
  assert np.max(abs(L.sum(0)))<1e-14 and np.max(abs(L@q))<1e-14
  assert np.max(abs(H.T@r['affine_lift']-np.eye(len(q))))<1e-13
if __name__=='__main__':unittest.main()
