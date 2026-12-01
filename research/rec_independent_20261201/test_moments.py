import numpy as np
from moments import summarize,atoms,return_heat,curvature
def test():
 m,v=summarize(.8,-.6,.75)
 assert abs(m-(1.5*.8-.6*.8**2))<1e-15
 assert v>0
 for lo in [0.,m/2]:
  en,w=atoms(m,v,lo)
  assert np.all(w>=0) and np.all(en>=0)
  assert abs(np.dot(w,en)-m)<1e-14
  assert abs(np.dot(w,(en-m)**2)-v)<1e-14
 J=np.array([[0.,1.,2.],[1.,0.,3.],[2.,3.,0.]])
 assert return_heat([0,1,2],J,.8)>0
 assert return_heat([0,1,2],J,1.)==0
 assert return_heat([0,1,2],J,1.2)<0
 assert abs(sum(curvature(.42)))<1e-14
 print('PASS positive capture moment realization and reversible return sign')
if __name__=='__main__':test()
