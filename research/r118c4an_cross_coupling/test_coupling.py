import unittest,numpy as np
from coupling import coupling,weights,coeff
class CouplingTest(unittest.TestCase):
 def test_uniform_width(self):
  p=q=np.array([.5]);dx=dy=da=db=np.ones(1);a,r,l,h,loss,k=coupling(p,q,dx,dy,da,db);self.assertAlmostEqual(r[0],.5);self.assertAlmostEqual((k*(r-a)-loss)[0],0.)
 def test_unequal_width(self):
  p=q=np.array([.5]);a,r,l,h,loss,k=coupling(p,q,np.ones(1),2*np.ones(1),np.ones(1),2*np.ones(1));self.assertAlmostEqual(r[0],.5);self.assertAlmostEqual((k*(r-a)-loss)[0],-.25);w=weights(p,q,r);self.assertTrue((w>=0).all());self.assertAlmostEqual(w.sum(),1.)
if __name__=='__main__':unittest.main()
