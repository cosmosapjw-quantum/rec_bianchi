"""Sequential acquisition with fixed budget, using only past paid values and known clock."""
import numpy as np
def select(ts,count,get):
    ts=np.asarray(ts,float)
    n=len(ts)
    if not 3<=count<=n or not np.all(np.diff(ts)>0):raise ValueError('time/budget domain')
    t=(ts-ts[0])/(ts[-1]-ts[0]);ids=[0];values=[np.asarray(get(0),float)];curv=[]
    for j in range(1,count-1):
        i=ids[-1];remain=count-j
        base=(1-t[i])/remain;ratio=1.
        if len(ids)>=3:
            h1=t[ids[-2]]-t[ids[-3]];h2=t[i]-t[ids[-2]]
            d1=(values[-2]-values[-3])/h1;d2=(values[-1]-values[-2])/h2
            k=2*np.linalg.norm(d2-d1)/(h1+h2)/max(np.linalg.norm(values[-1]),1e-300)
            if curv:ratio=float(np.clip((max(np.median(curv),1e-15)/max(k,1e-15))**(1/3),.5,2.))
            curv.append(k)
        target=t[i]+base*ratio
        k=int(np.argmin(abs(t-target)));k=int(np.clip(k,i+1,n-count+j))
        ids.append(k);values.append(np.asarray(get(k),float))
    ids.append(n-1);values.append(np.asarray(get(n-1),float))
    arr=np.array(values)
    assert len(ids)==count and np.all(np.diff(ids)>0) and np.isfinite(arr).all()
    return np.array(ids),arr
