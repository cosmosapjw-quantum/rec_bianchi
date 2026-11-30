import numpy as np, unittest
from adaptive_moments import reconstruct,split_partition
class TestMoments(unittest.TestCase):
 def test_reconstruct(self):
  x=np.linspace(-1,1,9);p=np.exp(-x*x);n=p*np.exp(.3*x-.6*x*x)
  for degree in [1,2]:
   z=reconstruct(x,p,n,[np.arange(len(x))],degree)
   assert np.all(z>0)
   for k in range(degree+1):assert abs((z-n)@x**k)<1e-10
 def test_partition(self):
  a=[np.arange(4),np.arange(4,9)];p=split_partition(a,0)
  assert np.array_equal(np.sort(np.concatenate(p)),np.arange(9))
if __name__=='__main__':unittest.main()
