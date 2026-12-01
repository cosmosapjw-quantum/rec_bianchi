import numpy as np
from numpy.polynomial.legendre import legvander
from numpy.polynomial.legendre import leggauss
C=np.array([[1.,0.,0.],[-3.,6.,0.],[5.,-30.,30.]])
M=np.array([[1.,0.,0.],[.5,1/6,0.],[1/3,1/6,1/30]])
def moment_to_coeff(m):
    a=np.zeros(m.shape[1:]+(7,));a[...,:3]=np.einsum('km,m...->...k',C,m);return a
def coeff_to_moment(a):return np.einsum('mk,...k->m...',M,a[...,:3])
def transport(A,ids,W,src):
    r=np.arange(ids.shape[1])[:,None];g=A[ids,r,src[None,:]]
    return np.einsum('brcmk,brck->mrc',W,g)
def transpose(bar,ids,W,src,z):
    r=np.broadcast_to(np.arange(ids.shape[1])[None,:,None],ids.shape);c=np.broadcast_to(src[None,None,:],ids.shape)
    q=np.einsum('brcmk,mrc->brck',W,z);np.add.at(bar,(ids,r,c),q)
def event_map(m,he,i,start):
    """Exact native mom3 GL5 event nodes and weights, fixed geometry only."""
    hh=he[:i];l,r=he[i-1:i+1];h=r-l;nr=m.nr;nc=313
    assert np.max(m.t(r))<hh[-1]
    u=np.full((nr,nc),l);nodes,weights=leggauss(5);ids=[];rays=[];channels=[];values=[];splits=0
    for _ in range(len(hh)+2):
      active=u<r
      if not active.any():break
      tt=m.t(u);j=np.searchsorted(hh,tt+2e-14,side='right')-1;before=j<0
      nk=hh[np.clip(j+1,0,len(hh)-1)];cross=m.ev(m.g,m.ev(m.f,nk)+m.lr)
      end=np.minimum(r,np.where(np.isfinite(cross),cross,r));end=np.where(active,end,u);span=end-u
      assert not np.any(active&(span<=0))
      splits+=int(np.count_nonzero(active&(end<r)))
      if i>1:
        k=np.clip(j,0,len(hh)-2);width=hh[k+1]-hh[k]
        mask=active&~before&(k>=start)
        rr,cc=np.nonzero(mask)
        if len(rr):
          ww=np.zeros((len(rr),5,7))
          for q,w in zip(nodes,weights):
            x=u+(q+1)*span/2
            z=2*np.clip((m.t(x)-hh[k])/width,0,1)-1
            P=legvander(z[mask],6);f=((x-l)/h)[mask];wt=(w*span/(2*h))[mask]
            ww+=wt[:,None,None]*f[:,None,None]**np.arange(5)[None,:,None]*P[:,None,:]
          ids.extend(k[mask]-start);rays.extend(rr);channels.extend(cc);values.append(ww)
      u=end
    else:raise RuntimeError('event count')
    I=np.asarray(ids,int);R=np.asarray(rays,int);C0=np.asarray(channels,int);W=np.concatenate(values) if values else np.empty((0,5,7))
    assert np.all(I<i-1-start)
    return I,R,C0,W,splits
def weak_forward(A,event,src,nr=32):
    i,r,c,w,_=event;out=np.zeros((nr,313,5))
    np.add.at(out,(r,c),np.einsum('smk,sk->sm',w,A[i,r,src[c]]))
    return out.transpose(2,0,1)
def weak_transpose(bar,event,src,z):
    i,r,c,w,_=event
    np.add.at(bar,(i,r,src[c]),np.einsum('smk,sm->sk',w,z[:,r,c].T))
