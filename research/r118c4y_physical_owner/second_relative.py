from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"r118c4w_constraint_h"))
from finite_h import *
from copy import copy
from types import SimpleNamespace
from scipy.interpolate import CubicSpline
from numpy.polynomial.legendre import leggauss
from limiter import analytic
D=Path(__file__).resolve().parent
def main(N=1773,mode="finite_constraint"):
 assert mode in ("constraint","shear","fixed","finite_constraint")
 c=context(128);ref=P/'r118c4h_goal_adjoint/goal_q3_128_-0.5.npz';q=np.load(ref);he=q['he'];c.v=np.stack([np.interp(he,c.he,c.v[:,j]) for j in range(c.v.shape[1])],axis=1);c.he=he;old=np.load(P/'r118c4t_paired_wide/FULL_FD_0.npz');tar=np.load(P/'r118c4q_full_gas_diffusion/COMPOSED.npz');v=old['y'];nr=c.nr;ep=2e-5;M0=Map(c,-.5);geo=np.load(D.parent.parent/'r118c4x_thomson_feedback/FEEDBACK2.npz');assert np.array_equal(geo['u'],he)
 deltaS=CubicSpline(he,geo['vig_2_response'][:,0].reshape(-1,3,3),axis=0)
 def ds(u):
  if u<he[0]:return -ep*c.clock.S(u)
  return deltaS(u)
 c1=copy(c);c1.clock=SimpleNamespace(S=lambda u:-.5*c.clock.S(u)+ds(u));M1=Map(c1,1.);gl,gw=leggauss(5);A=np.zeros((N,nr,314,7));DA=np.zeros_like(A);y=np.zeros(2);ys=[y.copy()];hs=[0.];hgeo=[0.];hgas=[0.];lims=[];act=[];checks=[];maxres=0.;mipos=1e99;t0=time.monotonic()
 # Relative Hamiltonian closure calibrated to the actual baseline H.
 # Shear is the H-normalized prescribed Map deformation; only gas internal/binding energy responds.
 rho0=3*299792458.**2*2.1842852410855023e-18**2/(8*np.pi*6.67430e-11);ev=1.602176634e-19;kB=1.380649e-23
 def hub(u,yy,delta,kind):
  h0=np.interp(u,c.ge,c.g['h']);S=-.5*c.clock.S(u);dS=ds(u);dS2=float(np.sum(dS*(2*S+dS)));D0=1-np.sum(S*S)/6;D1=D0-dS2/6
  geo=dS2/(6*D1)
  _,nh=c.model.cosmology(np.expm1(-u));x,T=yy*np.array([1.,3000.]);dx,dT=delta*np.array([1.,3000.])
  drho=nh*(13.598286071938324*ev*dx+1.5*kB*((1+c.model.f_he+x)*dT+dx*(T+dT)))
  gas=drho/(rho0*h0*h0*D1)
  delta2=0. if kind=='fixed' else geo+(gas if kind in ('constraint','finite_constraint') else 0.)
  return delta2/(np.sqrt(1+delta2)+1),geo/(np.sqrt(1+geo)+1),gas/(np.sqrt(1+geo+gas)+np.sqrt(1+geo))
 eh,eg,ea=hub(he[0],v[0],y,mode);hs[0]=eh;hgeo[0]=eg;hgas[0]=ea
 # Source baseline is recomputed with paired map (not a hidden re-fit).
 def integ(m,i,l,r,A,planck):
  U=m.mom3(i,l,r,A)
  if planck:
   for t,wt in zip(gl,gw):
    f=(t+1)/2;u=l+(r-l)*f;R=m.t(u)-(u-c.lr);b=p._planck_difference(c.ef[None,:]/(p.KB_NATIVE_EV_K*c.model.tcmb0_K*np.exp(-u)),R)
    for k in range(5):U[k]+=wt/2*b*f**k
  return U
 for i,r in enumerate(he[1:N+1],1):
  l=he[i-1];h=r-l;mid=(l+r)/2;U=integ(M0,i,l,r,A,True);V=integ(M1,i,l,r,A,True);dU=V-U+integ(M1,i,l,r,DA,False);W=np.einsum('kjm,mrc->kjrc',L,U);dW=np.einsum('kjm,mrc->kjrc',L,dU)
  F0=0.;dF=0.;O=np.zeros((3,nr,314));dO=np.zeros_like(O);G=[];J=[];stages=[]
  for j,u in enumerate([l,mid,r]):
   yy=(1-j/2)*v[i-1]+j/2*v[i];s,HH,Tr=c.snap(u,yy[0],yy[1]*3000,c.zero);a,w=M0.state(u);ap,wp=M1.state(u)
   f,o,_,_=pair(c,s,a,w,a,w,W[:,j],np.zeros_like(dW[:,j]),mass[:,j],0.,0.);F0+=f;O+=o
   stages.append((s,a,w,ap,wp,W[:,j],dW[:,j],mass[:,j],u,yy))
   _,_,gx,_=xjvp(s,ap,wp,W[0,j]+dW[0,j],mass[0,j]);_,_,gt,_,_,_=tjvp(c,s,ap,wp,W[0,j]+dW[0,j],yy[1]*3000,mass[0,j]);G.append([gx,gt/yy[1]])
  # Coupled small difference midpoint equations. Thermal uses exact rational finite x difference at baseline midpoint.
  G=np.array(G);c0=np.array([0.,.5,1.]);G0=(1-c0)@G;G1=c0@G;xm=(v[i-1,0]+v[i,0])/2;T0=(v[i-1,1]+v[i,1])/2;H=np.interp(mid,c.ge,c.g['h'])*2.1842852410855023e-18;Tr=c.model.tcmb0_K*np.exp(-mid)/3000;B=1+c.model.f_he;sc=p.COMPTON_GAMMA_PER_T4_S_INV_K4*(Tr*3000)**4/H;b0=sc*xm/(B+xm)
  def thermal(dx):
   dm=(y[0]+dx)/2;tn=y[1];
   for _ in range(3):
    eh,_,_=hub(mid,(v[i-1]+v[i])/2,np.array([dm,(y[1]+tn)/2]),mode);db=(sc*B*dm/((B+xm+dm)*(B+xm))-b0*eh)/(1+eh);b1=b0+db;tn=((1-h*(2+b1)/2)*y[1]+h*db*(Tr-T0))/(1+h*(2+b1)/2)
   return ((1-h*(2+b1)/2)*y[1]+h*db*(Tr-T0))/(1+h*(2+b1)/2)
  def actual(dx):
   tn=thermal(dx);yn=np.array([dx,tn]);F=0.;out=np.zeros((3,nr,314))
   for j,st in enumerate(stages):
    d=(1-j/2)*y+j/2*yn;eh,_,_=hub(st[-2],st[-1],d,mode);_,_,f,o=pair(c,*st[:-2],d[0],d[1]*3000,eh);F+=f;out+=o
   return dx-y[0]-h*F,yn,out
  dx=y[0]
  for _ in range(4):
   r0,yn,out=actual(dx);tn=yn[1];dm=(y[0]+dx)/2;dbx=sc*B/(2*(B+xm+dm)**2);b1=b0+sc*B*dm/((B+xm+dm)*(B+xm));dt=h*dbx*(Tr-T0-(tn+y[1])/2)/(1+h*(2+b1)/2);dx-=r0/(1-h*(G1[0]+G1[1]*dt))
  rr,yn,dO=actual(dx);maxres=max(maxres,abs(rr));assert abs(rr)<1e-25+1e-8*abs(dx-y[0]),(i,rr)
  fr=1/np.expm1(c.tab.energy_eV/(p.KB_NATIVE_EV_K*c.model.tcmb0_K*np.exp(-r)));co,ls,mi=reconstruct(O,fr);A[i-1]=co;dc=np.zeros_like(co);dc[...,:3]=np.einsum('ak,krc->rca',C,dO);lims.extend([i,*q] for q in ls);mipos=min(mipos,mi)
  # Reconstruct the perturbed polynomial on every represented cell; keep the linear first three moments as paired increments.
  if mode=='finite_constraint':
   co1,ls1,mi1=reconstruct(O+dO,fr);dc[...,3:]=co1[...,3:]-co[...,3:]
   mipos=min(mipos,mi1)
   for q0 in ls:
    ray,ch=map(int,q0[:2]);hi,diag=analytic(O[:,ray,ch],fr[ch],dO[:,ray,ch],co[ray,ch]);dg=float(np.linalg.norm(dc[ray,ch,3:]-hi)/max(np.linalg.norm(hi),1e-300));act.append(dict(step=i,ray=ray,channel=ch,finite=True,relative_to_directional=dg,perturbed_min_positive=mi1))
   for q0 in ls1:
    if tuple(q0[:2]) not in {tuple(q[:2]) for q in ls}:act.append(dict(step=i,ray=int(q0[0]),channel=int(q0[1]),new_active=True))
  else:
   for q0 in ls:
    ray,ch=map(int,q0[:2]);hi,diag=analytic(O[:,ray,ch],fr[ch],dO[:,ray,ch],co[ray,ch]);dc[ray,ch,3:]=hi;act.append(dict(step=i,ray=ray,channel=ch,analytic=True))
  DA[i-1]=dc;y=yn;ys.append(y.copy());eh,eg,ea=hub(r,v[i],y,mode);hs.append(eh);hgeo.append(eg);hgas.append(ea);
  with (D/"STEPS.jsonl").open("a") as f:f.write(json.dumps(dict(step=i,root=float(rr),min_positive=float(min(mi,mi1) if mode=="finite_constraint" else mi),limiter_count=len(ls),perturbed_limiter_count=(len(ls1) if mode=="finite_constraint" else len(ls)),state=(y/ep).tolist(),Hfrac=float(eh),Hshear=float(eg),Hgas=float(ea)),allow_nan=False)+"\n")
  if i%128==0 or i==N:
   print('step',i,'paired',y/ep,'seconds',time.monotonic()-t0,flush=True)
   np.savez_compressed(D/'PREFIX.npz',u=he[:i+1],dy=np.array(ys)/ep,last=A[i-1],last_d=DA[i-1]/ep,limits=np.array(lims),Hfrac=np.array(hs),Hshear=np.array(hgeo),Hgas=np.array(hgas))
 result=np.array(ys)/ep;expected=tar['dy'][:N+1,1];raw=np.load(P/'r118c4t_paired_wide/PAIRED.npz')['fd'][:N+1];fd=np.load(P/'r118c4t_paired_wide/FULL_FD_-2e-05.npz')
 out=dict(steps=N,mode=mode,max_Hfrac=float(np.max(np.abs(hs))),max_Hgas=float(np.max(np.abs(hgas))),eps=-ep,seconds=time.monotonic()-t0,terminal=result[-1].tolist(),analytic_terminal=expected[-1].tolist(),max_gap=np.max(abs(result-expected),axis=0).tolist(),prior_paired_gap=np.max(abs(raw-expected),axis=0).tolist(),root_residual=maxres,min_positive=mipos,limiter_count=len(lims),active=act,checks=checks,baseline_sha=sha(ref),feedback_sha=sha(D.parent.parent/'r118c4x_thomson_feedback/FEEDBACK2.npz'),scope='second full relative feedback iteration with C4X FEEDBACK2; current gas and H solved through relative Hamiltonian closure; baseline defect-corrected prescribed shear and rest matter. Finite limiter reconstruction. Not converged autonomous Einstein-Boltzmann.')
 if N==1773:
  out['baseline_last_relative']=rel(A[-1],old['last']);out['last_tangent_relative']=rel(DA[-1]/ep,tar['last_d'][1]);out['same_limiter_keys']=bool(np.array_equal(np.array(lims)[:,:3],old['limits'][:,:3]))
 np.savez_compressed(D/'PAIRED.npz',u=he[:N+1],dy=result,last=A[-1],last_d=DA[-1]/ep,limits=np.array(lims),Hfrac=np.array(hs),Hshear=np.array(hgeo),Hgas=np.array(hgas));(D/'PAIRED.json').write_text(json.dumps(out,indent=2,allow_nan=False,default=lambda x: float(x) if isinstance(x,np.floating) else int(x) if isinstance(x,np.integer) else bool(x) if isinstance(x,np.bool_) else str(x))+'\n');print(json.dumps(out,indent=2,default=lambda x: float(x) if isinstance(x,np.floating) else int(x) if isinstance(x,np.integer) else bool(x) if isinstance(x,np.bool_) else str(x)),flush=True)
if __name__=='__main__':
 D=D/'second_relative';D.mkdir(exist_ok=False);main(int(sys.argv[1]) if len(sys.argv)>1 else 1773,'finite_constraint')
