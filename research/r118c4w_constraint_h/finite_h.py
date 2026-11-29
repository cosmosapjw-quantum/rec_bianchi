"""Finite paired gas, diffusion and angular response using source baseline and stable increments."""
from pathlib import Path
import sys,json,hashlib,types,math,time
import numpy as np
D=Path(__file__).resolve().parent;P=D.parent;sys.path.insert(0,str(P/'r118c4u_paired_atomic'))
from paired import context,p,Map,L,C,mass,reconstruct,JumpResponse,invsolver,xjvp,tjvp,rel,sha
from full_bianchi_hyrec.trajectory import primitive_rates as pr,full_2012_atomic_source as fs
from full_bianchi_hyrec.recoil import original_hyrec_native as nd
from scipy.linalg import solve_banded
def alpha_delta(c,s,dT):
 # Finite cubic difference within each represented stencil, splitting at knots.
 tab=c.model.table;ratio=s.Tm_eV/s.Tr_eV;dr=dT*fs.KB_NATIVE_EV_K/s.Tr_eV
 if dr==0:return np.zeros(2)
 end=ratio+dr
 if end>1+1e-12 or end<pr.TM_OVER_TR_MIN:raise ValueError('paired alpha domain')
 it,ft,ht=pr._stencil(math.log(s.Tr_eV),math.log(pr.TR_MIN_EV),math.log(pr.TR_MAX_EV),pr.N_TR);wt,_=pr._cubic_weights_and_derivative(ft)
 h=(pr.TM_OVER_TR_MAX-pr.TM_OVER_TR_MIN)/(pr.N_TM-1);i,f,_=pr._stencil(ratio,pr.TM_OVER_TR_MIN,pr.TM_OVER_TR_MAX,pr.N_TM);df=dr/h
 # Cardinal basis polynomials coefficients increasing degree.
 K=np.array([[0,-1/3,.5,-1/6],[1,-.5,-1,.5],[0,1, .5,-.5],[0,-1/6,0,1/6]])
 # Exact finite polynomial difference w(f+df)-w(f), no subtraction.
 def dw(f,df):return df*(K[:,1]+K[:,2]*(2*f+df)+K[:,3]*(3*f*f+3*f*df+df*df))
 # only split if a real stencil boundary is crossed; continuous interpolation at node
 if end<=1.:j,_,_=pr._stencil(max(pr.TM_OVER_TR_MIN,end),pr.TM_OVER_TR_MIN,pr.TM_OVER_TR_MAX,pr.N_TM)
 else:j=i
 if j==i:
  dl=np.array([np.array([pr._source_dot4(tab.log_alpha[k,i-1+l,it-1:it+3],wt) for l in range(4)])@dw(f,df) for k in range(2)])
 else:
  sign=1 if j>i else -1;assert abs(j-i)<=1,'large stencil crossing outside bounded probe'
  d0=(1-f) if sign>0 else -f;d1=df-d0;f1=0 if sign>0 else 1
  dl=np.array([np.array([pr._source_dot4(tab.log_alpha[k,i-1+l,it-1:it+3],wt) for l in range(4)])@dw(f,d0)+np.array([pr._source_dot4(tab.log_alpha[k,j-1+l,it-1:it+3],wt) for l in range(4)])@dw(f1,d1) for k in range(2)])
 return s.Alpha_cgs*np.expm1(dl)
def diffusion_delta(c,T,dT):
 tab=np.column_stack((c.tab.energy_eV,c.tab.integrated_rates_s_inv.T));e=tab[:,0];rate=nd.populate_original_hyrec_diffusion(tab,T);u=rate.Aup_s_inv;d=rate.Adn_s_inv;du=np.zeros_like(u);dd=np.zeros_like(d);ratio=dT/T;V=nd.E21_EV**2*2*T*nd.K_B_EV_K/nd.M_H_EV_C2;dv=V*ratio
 def expdelta(g,base,delta):
  q=g/(T*nd.K_B_EV_K);dq=-q*dT/(T+dT);return np.exp(q)*(delta+(base+delta)*np.expm1(dq))
 du[100]=u[100]*ratio
 for b in range(101,140):
  dd[b]=expdelta(e[b]-e[b-1],u[b-1],du[b-1]);du[b]=(dv*tab[b,1]-(e[b]-e[b-1])**2*dd[b])/((e[b+1] if b<139 else nd.E21_EV)-e[b])**2
 dn2=expdelta(nd.E21_EV-e[139],u[139],du[139])/3
 dd[179]=d[179]*ratio
 for b in range(178,139,-1):
  du[b]=expdelta(e[b]-e[b+1],d[b+1],dd[b+1]);dd[b]=(dv*tab[b,1]-(e[b+1]-e[b])**2*du[b])/(e[b]-(e[b-1] if b>140 else nd.E21_EV))**2
 up2=expdelta(nd.E21_EV-e[140],d[140],dd[140])/3
 assert np.min(u+du)>=-1e-14*max(u.max(),1.) and np.min(d+dd)>=-1e-14*max(d.max(),1.)
 return du,dd,up2,dn2
def escape_diff(t,dt):
 t1=t+dt;p0,tr0=fs.accurate_escape_factors(t);p1,tr1=fs.accurate_escape_factors(t1);dtr=-np.exp(-t)*np.expm1(-dt);dp=np.zeros_like(t)
 small=(t<.03)&(t1<.03);large=(t>=.03)&(t1>=.03);cross=~(small|large);a=t[small];b=dt[small]
 # Polynomial finite Horner differences, including source's exact truncated series.
 coeff=[0.,.5,-1/6,1/24,-1/120,1/720,-1/5040];v=np.full_like(a,coeff[-1]);dv=np.zeros_like(a)
 for k in reversed(coeff[:-1]):dv=dv*(a+b)+v*b;v=v*a+k
 dp[small]=dv
 a=t[large];b=dt[large];dp[large]=(-dtr[large]-np.expm1(-a)*b/a)/(a+b)
 dp[cross]=p1[cross]-p0[cross]
 return p0,tr0,dp,dtr
def pair(c,s,a0,w0,a1,w1,I,dI,ms,dx,dT,eh=0.):
 # dT in Kelvin; all base states use the source snapshot at fixed H, Tr.
 x=s.xHII;x0=1-x;x1=x0-dx;assert 0<x+dx<1 and x1>0
 da=alpha_delta(c,s,dT);du,dd,up,dn=diffusion_delta(c,s.Tm_eV/fs.KB_NATIVE_EV_K,dT)
 drr=np.zeros((2,2));Lya=fs.LYA_FACT_CM3*s.H_s_inv/(s.nH_cgs*x0);dL=Lya*(dx+eh*x0)/x1;k=np.array([1.664786871919931,1.]);lyb=np.exp(-fs.E32_EV/s.Tr_eV);lyg=np.exp(-fs.E42_EV/s.Tr_eV);drr[0,0]=3*dL*(k[0]*lyb+1.953125*lyg);drr[1,1]=dL+up+dn
 dvr=np.zeros_like(s.Tvr);drv=np.zeros_like(s.Trv);dvr[1,139]=-dn;dvr[1,140]=-up;drv[1,139]=-du[139];drv[1,140]=-dd[140]
 dblock=np.zeros_like(s.Tvv);dblock[1,101:140]=-du[100:139];dblock[1,141:180]=-du[140:179];dblock[2,100:139]=-dd[101:140];dblock[2,140:179]=-dd[141:180]
 gamma=fs._original_escape_factors(s.Dtau)[0]*s.Tvv[0];dgamma=du+dd;ok=gamma>0;g1=gamma+dgamma
 dtau=(np.divide(s.Dtau*dgamma*x1,gamma*x0,out=np.zeros_like(gamma),where=ok)-s.Dtau*(dx/x0+eh))/(1+eh)
 w0=w0/w0.sum();w1=w1/w1.sum();dw=w1-w0;t=s.Dtau[None,:]/a0[:,None];dt=(dtau[None,:]-t*(a1-a0)[:,None])/a1[:,None]
 pi0,tr0,dpi,dtr=escape_diff(t,dt);pi1=pi0+dpi;tr1=tr0+dtr
 inv0=np.divide(pi0,gamma[None,:],out=np.broadcast_to(1/(a0[:,None]*s.Tvv[0]),pi0.shape).copy(),where=ok)
 dinv=np.divide(dpi-inv0*dgamma[None,:],g1[None,:],out=inv0*(-dx/x0-(a1-a0)[:,None]/a0[:,None])*a0[:,None]/a1[:,None],where=ok)
 # Transparent inverse exact: inv1/inv0=(x1/x0)*(a0/a1).
 dinv[:,~ok]=inv0[:,~ok]*((-dx/x0-eh)*a0[:,None]/a1[:,None]/(1+eh)-(a1-a0)[:,None]/a1[:,None])
 D0=w0@inv0;dD=dw@inv0+w1@dinv;vv0=1/D0;vv1=1/(D0+dD);dvv=-dD*vv0*vv1
 I0=I[:,:,:311];DI=dI[:,:,:311];J0=np.einsum('i,ij,kij->kj',w0,1-pi0,I0);dJ=np.einsum('i,ij,kij->kj',dw,1-pi0,I0)+np.einsum('i,ij,kij->kj',w1,1-pi1,DI)-np.einsum('i,ij,kij->kj',w1,dpi,I0)
 bv0=x0*vv0[None,:]*J0;dbv=x1*vv1[None,:]*dJ+(x1*dvv[None,:]-dx*vv0[None,:])*J0
 # alpha x²-alpha_eq saha x1; Lya*x1 is constant.
 aeq=s.Alpha_cgs-s.DAlpha_cgs;ds=s.nH_cgs*(da*x*x+(s.Alpha_cgs+da)*dx*(2*x+dx)+aeq*s.saha_ratio*dx)
 ly0=np.einsum('i,i,kij->kj',w0,a0,I[:,:,311:]);dly=np.einsum('i,kij->kj',dw*a0+w1*(a1-a0),I[:,:,311:])+np.einsum('i,i,kij->kj',w1,a1,dI[:,:,311:])
 br0=ms[:,None]*s.sr[None,:]+3*Lya*x0*ly0[:,::-1]*k;dbr=ms[:,None]*ds[None,:]+3*Lya*x0*(dly+eh*(ly0+dly))[:,::-1]*k
 r0,v0=invsolver(s,vv0)(bv0.T,br0.T)
 def nb(v,block):
  b=np.zeros_like(v);b[1:]+=v[:-1]*block[1,1:,None];b[:-1]+=v[1:]*block[2,:-1,None];return b
 s1=types.SimpleNamespace(Trr=s.Trr+drr,Trv=s.Trv+drv,Tvr=s.Tvr+dvr,Tvv=s.Tvv+dblock)
 dr,dv=invsolver(s1,vv1)(dbv.T-dvr.T@r0-dvv[:,None]*v0-nb(v0,dblock),dbr.T-drr@r0-drv@v0)
 den=x0*gamma;den1=x1*g1;dden=x1*dgamma-dx*gamma
 q0=np.divide(-(s.Tvr.T@r0+nb(v0,s.Tvv)),den[:,None],out=np.zeros_like(v0),where=ok[:,None])
 dq=np.divide(-(s1.Tvr.T@dr+dvr.T@r0+nb(dv,s1.Tvv)+nb(v0,dblock))-q0*dden[:,None],den1[:,None],out=np.zeros_like(v0),where=ok[:,None])
 q0=q0.T;dq=dq.T;o=I0+(q0[:,None,:]-I0)*tr0[None,:,:];do=DI+(dq[:,None,:]-DI)*tr1[None,:,:]+(q0[:,None,:]-I0)*dtr[None,:,:]
 mask=s.Dtau<=1e-30;assert np.array_equal(mask,s.Dtau+dtau<=1e-30);o[:,:,mask]=I0[:,:,mask];do[:,:,mask]=DI[:,:,mask]
 def ly(r):return np.broadcast_to(np.stack([r[1]/3,r[0]*lyb,r[0]*lyg],axis=1)[:,None,:],(3,len(a0),3))
 y0=ly(r0)/x0;dy=ly(dr)/x1+y0*dx/x1;sr=np.sum(s.nH_cgs*(s.saha_ratio*x0*s.DAlpha_cgs+s.Alpha_cgs*(x*x-s.saha_ratio*x0)));F0=(s.Beta_s_inv@r0-ms*sr)/s.H_s_inv;dF=((s.Beta_s_inv@dr-ms*ds.sum())/s.H_s_inv-eh*F0)/(1+eh)
 return float(F0[0]),np.concatenate([o,y0],axis=2),float(dF[0]),np.concatenate([do,dy],axis=2)
