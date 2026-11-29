from pathlib import Path
D=Path(__file__).resolve().parent;V=D.parent/'r118c4v_finite_pair'
s=(V/'finite.py').read_text()
def ch(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b)
ch('ms,dx,dT):','ms,dx,dT,eh=0.):')
ch('dL=Lya*dx/x1','dL=Lya*(dx+eh*x0)/x1')
ch('dtau=np.divide(s.Dtau*dgamma*x1,gamma*x0,out=np.zeros_like(gamma),where=ok)-s.Dtau*dx/x0','dtau=(np.divide(s.Dtau*dgamma*x1,gamma*x0,out=np.zeros_like(gamma),where=ok)-s.Dtau*(dx/x0+eh))/(1+eh)')
ch('dinv[:,~ok]=inv0[:,~ok]*(-dx/x0*a0[:,None]/a1[:,None]-(a1-a0)[:,None]/a1[:,None])','dinv[:,~ok]=inv0[:,~ok]*((-dx/x0-eh)*a0[:,None]/a1[:,None]/(1+eh)-(a1-a0)[:,None]/a1[:,None])')
ch('dbr=ms[:,None]*ds[None,:]+3*Lya*x0*dly[:,::-1]*k','dbr=ms[:,None]*ds[None,:]+3*Lya*x0*(dly+eh*(ly0+dly))[:,::-1]*k')
ch('dF=(s.Beta_s_inv@dr-ms*ds.sum())/s.H_s_inv','dF=((s.Beta_s_inv@dr-ms*ds.sum())/s.H_s_inv-eh*F0)/(1+eh)')
(D/'finite_h.py').write_text(s)
