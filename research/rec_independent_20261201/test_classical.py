import numpy as np
from classical import source, qss, rate, escape, run
def test():
 a,b,d,w,x=1.7,20.,2.,.01,.4
 y,dx=qss(a,b,d,w,x)
 assert abs(a-b*y-d*(y-4*w*(1-x-y)))<1e-14
 assert abs(dx+a-b*y)<1e-14
 src=source()
 for z in [900.,1100.,1500.]:
  for x in [.1,.5,.9]:
   tm=src.tcmb0_K*(1+z)*.999
   u=-np.log1p(z)
   g=rate(src,u,x,tm,'emla',0.,False)
   ref=src.hydrogen_rhs_ln_a(z=z,x_HII=x,x_e=x,Tm_K=tm)
   assert abs(g-ref)<1e-9*max(1.,abs(ref)),(g,ref)
 for tau in [.01,1.,10.,1e5]:
  assert escape(tau,.1)<=escape(tau,0.)+1e-14
 print('PASS: QSS, actual primitive EMLA parity, angular Jensen')
if __name__=='__main__':test()
