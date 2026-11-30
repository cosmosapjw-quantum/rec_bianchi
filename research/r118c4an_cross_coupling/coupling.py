"""Frechet coupling for local two-hat event measures."""
import numpy as np
def coupling(p,q,dx,dy,da,db):
 lo=np.maximum(0.,p+q-1);hi=np.minimum(p,q);prod=p*q
 k=dx*db+dy*da;loss=dx*da*p*(1-p)+dy*db*q*(1-q)
 r0=np.divide(loss,k,out=np.zeros_like(loss),where=k!=0)+prod
 r=np.clip(r0,lo,hi);r=np.where(k==0,prod,r)
 rmin=np.where(k>=0,lo,hi);rmax=np.where(k>=0,hi,lo)
 return prod,r,rmin,rmax,loss,k
def weights(p,q,r):
 a=np.array([1-p-q+r,q-r,p-r,r]);assert np.min(a)>=-3e-15
 return np.maximum(a,0.)
def matrix(i,j,p,q,r,w,N,M):
 a=weights(p,q,r);z=np.zeros(N*M)
 for di,dj,v in [(0,0,a[0]),(0,1,a[1]),(1,0,a[2]),(1,1,a[3])]:
  z+=np.bincount((i+di)*M+j+dj,weights=w*v,minlength=N*M)
 return z.reshape(N,M)
def coeff(x,y,C):
 # coefficient vector for arbitrary inner/outer nodal activities
 d=x[:,None]-y[None,:];return np.r_[-np.sum(d*C,axis=1),np.sum(d*C,axis=0)]
