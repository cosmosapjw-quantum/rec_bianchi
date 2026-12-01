"""Fixed-coefficient Schur block and retarded inverse helpers."""
import numpy as np
from scipy.linalg import solve
def block_response(A,B):
    A=np.asarray(A,float);B=np.asarray(B,float);sc=np.max(abs(A),axis=1)
    assert np.all(sc>0)
    return solve(A/sc[:,None],B/sc[:,None],check_finite=True)
def retarded_linear(u,delay,slope):
    assert delay>=0 and slope>0
    return u-delay/slope
def project(nu,q):
    nu=np.asarray(nu,float);q=np.asarray(q,float);assert np.all(np.diff(nu)>0) and q.min()>=nu.min() and q.max()<=nu.max()
    j=np.clip(np.searchsorted(nu,q,side='right')-1,0,len(nu)-2)
    f=(q-nu[j])/(nu[j+1]-nu[j]);P=np.zeros((len(q),len(nu)));P[np.arange(len(q)),j]=1-f;P[np.arange(len(q)),j+1]=f
    assert np.max(abs(P.sum(1)-1))<1e-14 and np.max(abs(P@nu-q))/max(abs(q))<1e-14
    return P
