"""Chronological selection using only acquired observations and prior frozen weights."""
import numpy as np
def select(ts,count,get,weight=None):
    ts=np.asarray(ts,float);n=len(ts)
    if not 3<=count<=n or not np.all(np.diff(ts)>0):raise ValueError('time/budget domain')
    w=None if weight is None else np.asarray(weight,float)
    if w is not None and (not np.isfinite(w).all() or np.any(w<0) or w.sum()<=0):raise ValueError('weight domain')
    def norm(a):
        return np.linalg.norm(a) if w is None else float(w@abs(a))
    t=(ts-ts[0])/(ts[-1]-ts[0]);ids=[0];values=[np.array(get(0),float,copy=True)];curv=[]
    if w is not None and w.shape!=values[0].shape:raise ValueError('weight shape')
    for j in range(1,count-1):
        i=ids[-1];remain=count-j;base=(1-t[i])/remain;ratio=1.
        if len(ids)>=3:
            h1=t[ids[-2]]-t[ids[-3]];h2=t[i]-t[ids[-2]]
            d1=(values[-2]-values[-3])/h1;d2=(values[-1]-values[-2])/h2
            k=2*norm(d2-d1)/(h1+h2)/max(norm(values[-1]),1e-300)
            if curv:ratio=float(np.clip((max(np.median(curv),1e-15)/max(k,1e-15))**(1/3),.5,2.))
            curv.append(k)
        target=t[i]+base*ratio;k=int(np.clip(np.argmin(abs(t-target)),i+1,n-count+j))
        ids.append(k);values.append(np.array(get(k),float,copy=True))
    ids.append(n-1);values.append(np.array(get(n-1),float,copy=True));arr=np.array(values)
    assert len(ids)==count and np.all(np.diff(ids)>0) and np.isfinite(arr).all()
    return np.array(ids),arr
