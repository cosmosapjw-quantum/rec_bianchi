import numpy as np,unittest
from history_reduce import coeff
class Test(unittest.TestCase):
 def test_conductance_scale(self):
  x=np.array([0.,1.]);y=np.array([2.]);C=np.array([[2.],[3.]]);p=np.array([1.,2.]);act=np.array([4.]);d,b,K,q=coeff(C,p,act,x,y)
  assert np.array_equal(d,[2,1.5]) and np.array_equal(b,[8,12])
  assert np.array_equal(K,[-4,-1.5]) and q==-28
if __name__=='__main__':unittest.main()
