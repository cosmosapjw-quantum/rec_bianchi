"""Driven, finite positive photon stock closure and frozen graph exponential reference."""
import numpy as np
from scipy.linalg import cho_factor,cho_solve
from scipy.sparse.linalg import expm_multiply
def force_stock(v,r0,r1,mode,survival=None):
    assert np.all(v>0) and np.all(r0>0) and np.all(r1>0)
    ratio=r1/r0
    if mode=='additive':return np.minimum(1.,ratio)*v+np.maximum(r1-r0,0.)
    if mode=='multiplicative':return ratio*v
    if mode=='turnover':
        assert survival is not None and np.all((survival>=0)&(survival<=1))
        d=np.minimum(1.,ratio)*survival
        return d*v+(r1-d*r0)
    raise ValueError(mode)
def prep(C,p,dt):
    X=dt*C;di=p+X.sum(1);return di,X,(X.T/di)@X
def factor(q,di,X,K):
    S=np.diag(q+X.sum(0))-K
    return cho_factor(S,lower=True,check_finite=True)
def delta_from_prepared(p,q,u,v,di,X,F):
    a=u/p;b=v/q
    f=X*(b[None,:]-a[:,None]);ri=f.sum(1);ro=-f.sum(0)
    db=cho_solve(F,ro+X.T@(ri/di),check_finite=False);da=(ri+X@db)/di
    return p*da,q*db
def collision_increment(C,p,q,u,v,dt):
    di,X,K=prep(C,p,dt);F=factor(q,di,X,K)
    return delta_from_prepared(p,q,u,v,di,X,F)
def frozen_delta(L,n,t,forcing=None):
    force=t*(L@n if forcing is None else forcing);amp=float(np.max(abs(force)))
    if amp==0:return np.zeros_like(n)
    M=np.zeros((len(n)+1,len(n)+1));M[:-1,:-1]=t*L;M[:-1,-1]=force/amp
    b=np.zeros(len(n)+1);b[-1]=1.
    return amp*expm_multiply(M,b,traceA=float(np.trace(M)))[:-1]
