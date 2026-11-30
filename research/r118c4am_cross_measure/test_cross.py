import unittest,numpy as np
from cross_measure import projection
class CrossTest(unittest.TestCase):
 def test_direct(self):
  x=np.array([0.,1.]);y=np.array([2.,3.]);a=np.array([1.,2.]);b=np.array([3.,5.]);t=np.array([.25,.9]);s=np.array([2.4,2.8]);w=np.array([2.,3.])
  C,di,do,N,E,g,ge=projection(x,y,a,b,t,s,w)
  self.assertAlmostEqual(di.sum()+do.sum(),0)
  self.assertAlmostEqual(x@di+y@do,E)
  self.assertAlmostEqual((C*(b[None,:]-a[:,None])).sum(),N)
  self.assertTrue((C>=0).all())
if __name__=='__main__':unittest.main()
