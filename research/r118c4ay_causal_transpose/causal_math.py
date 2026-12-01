import numpy as np
def donors(t,q,k,linear):
    t=np.asarray(t,float);q=np.asarray(q,float);assert 0<=k<len(t) and np.all(np.diff(t)>0)
    assert np.all(q<t[k]+1e-14)
    idx=np.zeros(q.shape+(2,),int);w=np.zeros(q.shape+(2,))
    if k==0:return idx,w
    valid=q>=t[0];j=np.clip(np.searchsorted(t,q,side='right')-1,0,k-1)
    idx[...,0]=j;idx[...,1]=np.minimum(j+1,k-1)
    f=np.zeros_like(q);ok=valid&(j<k-1)&linear
    f[ok]=(q[ok]-t[j[ok]])/(t[j[ok]+1]-t[j[ok]])
    assert np.all((f>=0)&(f<=1+1e-13))
    w[...,0]=np.where(valid,1-f,0);w[...,1]=np.where(valid,f,0)
    return idx,w
def gather(x,j,w,src):
    ray=np.arange(j.shape[0])[:,None]
    return sum(w[...,k]*x[j[...,k],ray,src[None,:]] for k in range(2))
def scatter(bar,j,w,src,z):
    ray=np.broadcast_to(np.arange(j.shape[0])[:,None],j.shape[:2]);src=np.broadcast_to(src[None,:],j.shape[:2])
    for k in range(2):np.add.at(bar,(j[...,k],ray,src),w[...,k]*z)
