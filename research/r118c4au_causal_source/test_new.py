import numpy as np
from schedule import select
t=np.linspace(0,1,128);a=np.exp(t[:,None]*np.array([.3,1.,3.]))
for count in [5,9,17,33]:
 seen=[]
 def get(i):
  assert not seen or i>seen[-1]
  seen.append(i);return a[i].copy()
 ids,values=select(t,count,get)
 assert list(ids)==seen and len(ids)==count and ids[0]==0 and ids[-1]==127
 assert np.all(np.diff(ids)>0) and np.array_equal(values,a[ids])
print('exact causal callback budget and chronological test passed')
