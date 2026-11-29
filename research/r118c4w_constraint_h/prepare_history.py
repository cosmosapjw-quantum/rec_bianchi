from pathlib import Path
D=Path(__file__).resolve().parent;V=D.parent/'r118c4v_finite_pair'
s=(V/'history.py').read_text().replace('from finite import *','from finite_h import *')
s=s.replace('def main(N=256):','def main(N=256,mode="constraint"):')
s=s.replace('def main(N=256,mode="constraint"):\n','def main(N=256,mode="constraint"):\n assert mode in ("constraint","shear","fixed")\n')
s=s.replace('y=np.zeros(2);ys=[y.copy()];','y=np.zeros(2);ys=[y.copy()];hs=[0.];hgeo=[0.];hgas=[0.];')
s=s.replace(' # Source baseline is recomputed', ''' # Relative Hamiltonian closure calibrated to the actual baseline H.
 # Shear is the H-normalized prescribed Map deformation; only gas internal/binding energy responds.
 rho0=3*299792458.**2*2.1842852410855023e-18**2/(8*np.pi*6.67430e-11);ev=1.602176634e-19;kB=1.380649e-23
 def hub(u,yy,delta,kind):
  h0=np.interp(u,c.ge,c.g['h']);S=c.clock.S(u);sigma2=float(np.sum(S*S));D0=1-.5**2*sigma2/6;D1=1-(-.5-ep)**2*sigma2/6
  geo=(((-.5-ep)**2-.5**2)*sigma2/6)/D1
  _,nh=c.model.cosmology(np.expm1(-u));x,T=yy*np.array([1.,3000.]);dx,dT=delta*np.array([1.,3000.])
  drho=nh*(13.598286071938324*ev*dx+1.5*kB*((1+c.model.f_he+x)*dT+dx*(T+dT)))
  gas=drho/(rho0*h0*h0*D1)
  delta2=0. if kind=='fixed' else geo+(gas if kind=='constraint' else 0.)
  return delta2/(np.sqrt(1+delta2)+1),geo/(np.sqrt(1+geo)+1),gas/(np.sqrt(1+geo+gas)+np.sqrt(1+geo))
 eh,eg,ea=hub(he[0],v[0],y,mode);hs[0]=eh;hgeo[0]=eg;hgas[0]=ea
 # Source baseline is recomputed''')
s=s.replace('stages.append((s,a,w,ap,wp,W[:,j],dW[:,j],mass[:,j]))','stages.append((s,a,w,ap,wp,W[:,j],dW[:,j],mass[:,j],u,yy))')
s=s.replace('dm=(y[0]+dx)/2;db=sc*B*dm/((B+xm+dm)*(B+xm));b1=b0+db;', 'dm=(y[0]+dx)/2;tn=y[1];\n   for _ in range(3):\n    eh,_,_=hub(mid,(v[i-1]+v[i])/2,np.array([dm,(y[1]+tn)/2]),mode);db=(sc*B*dm/((B+xm+dm)*(B+xm))-b0*eh)/(1+eh);b1=b0+db;tn=((1-h*(2+b1)/2)*y[1]+h*db*(Tr-T0))/(1+h*(2+b1)/2)\n   ')
# thermal function retains original final return (same computed tn)
s=s.replace('d=(1-j/2)*y+j/2*yn;_,_,f,o=pair(c,*st,d[0],d[1]*3000);','d=(1-j/2)*y+j/2*yn;eh,_,_=hub(st[-2],st[-1],d,mode);_,_,f,o=pair(c,*st[:-2],d[0],d[1]*3000,eh);')
# Newton preconditioner from prior gas derivative; fixed point thermal feedback accounted by actual residual.
s=s.replace('DA[i-1]=dc;y=yn;ys.append(y.copy());','DA[i-1]=dc;y=yn;ys.append(y.copy());eh,eg,ea=hub(r,v[i],y,mode);hs.append(eh);hgeo.append(eg);hgas.append(ea);')
s=s.replace('limiter_count=len(ls),state=(y/ep).tolist()','limiter_count=len(ls),state=(y/ep).tolist(),Hfrac=float(eh),Hshear=float(eg),Hgas=float(ea)')
s=s.replace('out=dict(steps=N,eps=-ep,','out=dict(steps=N,mode=mode,max_Hfrac=float(np.max(np.abs(hs))),max_Hgas=float(np.max(np.abs(hgas))),eps=-ep,')
s=s.replace("scope='finite paired x,T, geometry and incident source coefficients, nonlinear small-variable root, fixed H and clocks; finite weak history, limiter branch linearization only if active'","scope='finite paired H,x,T,geometry and incident source coefficients; relative Hamiltonian closure with prescribed shear/coframe and rest of matter, not autonomous Einstein evolution; limiter response linearized on active branches'")
s=s.replace("last_d=DA[i-1]/ep,limits=np.array(lims))","last_d=DA[i-1]/ep,limits=np.array(lims),Hfrac=np.array(hs),Hshear=np.array(hgeo),Hgas=np.array(hgas))")
s=s.replace("last_d=DA[-1]/ep,limits=np.array(lims))","last_d=DA[-1]/ep,limits=np.array(lims),Hfrac=np.array(hs),Hshear=np.array(hgeo),Hgas=np.array(hgas))")
s=s.replace("if __name__=='__main__':main(int(sys.argv[1]) if len(sys.argv)>1 else 256)","if __name__=='__main__':\n D=D/sys.argv[2];D.mkdir(exist_ok=False);main(int(sys.argv[1]),sys.argv[2])")
(D/'history.py').write_text(s)
