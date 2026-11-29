"""Relative Bianchi-I / polarized Thomson moment response on actual REC accepted history.
The original prescribed shear and scalar H define a defect-corrected background:
the remaining physical anisotropic stress inferred from the baseline is held fixed.
This is a first-order-in-anisotropy brightness closure, not the full spectral owner.
"""
from pathlib import Path
import sys,ctypes as ct,numpy as np,json,hashlib,gzip,time
from scipy.interpolate import CubicSpline
from scipy.linalg import expm
D=Path(__file__).resolve().parent;P=D.parent;W=P/'r118c4w_constraint_h';sys.path.insert(0,str(W));from finite_h import context,p,sha
H0=2.1842852410855023e-18;c0=299792458.;sig=6.6524587051e-29;kB=1.380649e-23;ev=1.602176634e-19
RHO0=3*c0*c0*H0*H0/(8*np.pi*6.67430e-11);ARAD=np.pi**2*kB**4/(15*(1.054571817e-34)**3*c0**3)
PIN='ea7b910f86226bea2b09e2e8713d110590f9a6c6'
def rel(x,y):return float(np.linalg.norm(x-y)/max(np.linalg.norm(y),1e-300))
def libload():
 v=json.loads((D/'VIG_ID.json').read_text());lib=Path(v['target'])/'release/libc4x_vig_probe.so';assert sha(lib)==v['binary_sha'] and v['commit']==PIN
 l=ct.CDLL(str(lib));l.probe_env.restype=ct.c_int;assert l.probe_env()==0
 ptr=np.ctypeslib.ndpointer(dtype=np.float64,flags='C_CONTIGUOUS')
 l.moment.argtypes=[ct.c_double,ct.c_double,ct.c_size_t,ct.c_size_t,ptr];l.moment.restype=ct.c_int
 return l
class Moments:
 def __init__(self):self.lib=libload();self.width=0.;self.calls=0;self.refused=0;self.checks=[]
 def get(self,a,h,k):
  y=np.zeros(2);rc=self.lib.moment(float(a),float(h),0,k,y);self.calls+=1
  if rc:self.refused+=1;raise ValueError(('damped_moment',a,h,k,rc))
  v=(y[0]+y[1])/2;self.width=max(self.width,float((y[1]-y[0])/max(abs(v),1e-300)))
  return v
 def step(self,y,kappa,C,g0,g1,h,kind):
  # x'= -diag(kappa)x + C x + linearly interpolated external g.
  if kind=='vig':
   e=np.exp(-kappa*h);a=np.array([self.get(k,h,0) for k in kappa]);b=np.array([self.get(k,h,1)/h for k in kappa])
   A=np.eye(len(kappa))-b[:,None]*C;rhs=e[:,None]*y+(a-b)[:,None]*(C@y+g0)+b[:,None]*g1
   return np.linalg.solve(A,rhs)
  # Independent exact frozen-coefficient block exponential with affine forcing.
  M=C-np.diag(kappa);n=len(kappa);A=np.zeros((3*n,3*n));A[:n,:n]=M;A[:n,n:2*n]=np.eye(n);A[n:2*n,2*n:]=np.eye(n)
  z=np.vstack([y,g0,(g1-g0)/h]);return (expm(h*A)@z)[:n]
def main():
 ctx=context(128);ref=P/'r118c4h_goal_adjoint/goal_q3_128_-0.5.npz';he=np.load(ref)['he'];v=np.load(P/'r118c4t_paired_wide/FULL_FD_0.npz')['y'];old=np.load(W/'finite_constraint/PAIRED.npz');ep=2e-5
 assert np.array_equal(he,old['u']);u0=he[0];u1=he[-1];S0=lambda u:-.5*ctx.clock.S(u);Sdot=lambda u:-.5*ctx.clock.S(u,1)
 h0=CubicSpline(ctx.ge,np.log(ctx.g['h']));q0=lambda u:-1-float(h0(u,1));hr=lambda u:np.exp(h0(u))
 # H-only recombination, exact source nH m^-3. Before accepted start use actual BASS ne.
 X=CubicSpline(he,v[:,0]);Temp=CubicSpline(he,v[:,1]*3000);nepre=CubicSpline(ctx.ge,np.log(ctx.g['ne']))
 def nh(u):return ctx.model.cosmology(np.expm1(-u))[1]
 def ne(u):return np.exp(nepre(u)) if u<u0 else nh(u)*X(u)
 def gamma(u):return c0*sig*ne(u)/(H0*hr(u))
 def omega(u):return ARAD*(ctx.model.tcmb0_K*np.exp(-u))**4/(RHO0*hr(u)**2)
 dy=CubicSpline(he,old['dy']*ep);M=Moments();cases=[];arr={}
 # Include prehistory from actual BASS initial, initialize screen perturbation at zero there.
 pre=np.unique(np.r_[ctx.ge[(ctx.ge<u0)&(ctx.ge>=ctx.ge[0])],u0]);assert pre[-1]==u0
 def base_run(sub,kind):
  y=np.zeros((2,9));hist=[]
  def step(l,r,y):
   h=r-l;mid=(l+r)/2;g=gamma(mid);k=np.array([.3*g,g]);C=np.array([[0.,0.],[-g/5,0.]])
   def f(u):s=S0(u).ravel();return np.stack([4*s/15,-8*s/15])
   return M.step(y,k,C,f(l),f(r),h,kind)
  for l,r in zip(pre,pre[1:]):
   for a,b in zip(np.linspace(l,r,sub+1),np.linspace(l,r,sub+1)[1:]):y=step(a,b,y)
  hist=[y.copy()]
  for l,r in zip(he,he[1:]):
   for a,b in zip(np.linspace(l,r,sub+1),np.linspace(l,r,sub+1)[1:]):y=step(a,b,y)
   hist.append(y.copy())
  return np.array(hist)
 def response(base,sub,kind,gas):
  B=CubicSpline(he,base,axis=0);z=np.zeros((3,9));z[0]=(-ep*ctx.clock.S(u0)).ravel();# prehistory polarized response for proportional shear, before u0
  z[1:]=(ep/.5)*base[0];hist=[z.copy()];HH=[];con=[];work=[]
  def coefficients(u,zz):
   S=S0(u);ds=zz[0].reshape(3,3);dS2=float(np.sum(ds*(2*S+ds)));D0=1-np.sum(S*S)/6;D1=D0-dS2/6
   dx,dT=gas(u)*[1.,3000.];T=Temp(u);x=X(u);dW=1.5*kB*((1+ctx.model.f_he+x)*dT+dx*(T+dT));dr=nh(u)*(13.598286071938324*ev*dx+dW);dptr=2*nh(u)*dW
   h=hr(u);dr0=dr/(RHO0*h*h);dt0=dptr/(RHO0*h*h);dh2=(dS2/6+dr0)/D1;eh=dh2/(np.sqrt(1+dh2)+1)
   q=q0(u);dq=dS2/3+(.5*(dr0+dt0)-(q-np.sum(S*S)/3)*dh2)/(1+dh2)
   G=gamma(u);dG=G*(dx/max(x,1e-300)-eh)/(1+eh);G1=G+dG;om=omega(u);om1=om/(1+dh2)
   assert D1>0 and G1>=0 and 2-q-dq>0
   J,Pm=B(u);force=(Sdot(u)-(q-2)*S).ravel()
   f=np.stack([dq*S.ravel()-dh2/(1+dh2)*force,-.3*dG*J,-dG*(Pm+J/5)])
   C=np.array([[0.,0.,3*om1],[4/15,0.,0.],[-8/15,-G1/5,0.]])
   return np.array([2-q-dq,.3*G1,G1]),C,f,eh,dh2,dr0,D0,D1
  def step(l,r,z):
   mid=(l+r)/2;h=r-l;guess=z.copy()
   for _ in range(4):
    k,C,ff,*_=coefficients(mid,(z+guess)/2)
    # freeze nonlinear coefficients and external forcing at midpoint. Linear state coupling solved implicitly.
    nxt=M.step(z,k,C,ff,ff,h,kind)
    if rel(nxt,guess)<2e-13:guess=nxt;break
    guess=nxt
   return guess
  for l,r in zip(he,he[1:]):
   for a,b in zip(np.linspace(l,r,sub+1),np.linspace(l,r,sub+1)[1:]):z=step(a,b,z)
   hist.append(z.copy())
  hist=np.array(hist)
  for u,z in zip(he,hist):
   k,C,f,eh,d2,dr,D0,D1=coefficients(u,z);HH.append(eh);con.append((1+d2)*D1-D0-dr)
  return hist,np.array(HH),np.array(con)
 # first- and second-refinement VIG and independent exact frozen matrix exponential.
 start=time.monotonic();base=base_run(1,'vig');base2=base_run(2,'vig');base_ref=base_run(2,'exact')
 for sub,kind,b in [(1,'vig',base),(2,'vig',base2),(2,'exact',base_ref)]:
  s,H,res=response(b,sub,kind,dy);k=f'{kind}_{sub}';arr[k+'_base']=b;arr[k+'_response']=s;arr[k+'_Hfrac']=H;arr[k+'_constraint']=res
  cases.append(dict(case=k,max_S_norm=float(np.max(np.linalg.norm(s[:,0],axis=1))),max_P_norm=float(np.max(np.linalg.norm(s[:,2],axis=1))),max_Hfrac=float(np.max(abs(H))),max_constraint_abs=float(np.max(abs(res))),terminal_S=s[-1,0].tolist()))
  print(cases[-1],flush=True)
 # Angular and frame evolution for actual recovered relative geometry, source convention D'=-S D.
 s=arr['vig_2_response'][:,0].reshape(-1,3,3);D1=np.eye(3);D0=D1.copy();diff=[np.zeros((3,3))];deterr=0.
 for j,(l,r) in enumerate(zip(he,he[1:])):
  h=r-l;S=S0((l+r)/2);d=(s[j]+s[j+1])/2;D0=expm(-h*S)@D0;D1=expm(-h*(S+d))@D1;diff.append(D1-D0);deterr=max(deterr,abs(np.linalg.det(D1)-1))
 arr.update(u=he,Sbase=np.array([S0(u) for u in he]),Ddiff=np.array(diff),gas=old['dy']*ep)
 # Angular quadrature validation of the derived Thomson moments, actual 32 rays.
 n=ctx.n;w=ctx.w;I=np.eye(3);Proj=I-n[:,:,None]*n[:,None,:];S=np.array([[.6,.13,.07],[.13,-.4,.11],[.07,.11,-.2]])
 Xs=-2*np.einsum('ni,ij,nj->n',n,S,n)[:,None,None]*Proj
 stf=lambda x:x-np.trace(x)*I/3
 J=stf(np.einsum('n,nij->ij',w,Xs));Pm=stf(np.einsum('n,n,ni,nj->ij',w,np.trace(Xs,axis1=1,axis2=2),n,n))
 JJ=np.einsum('n,nij->ij',w,Xs);L=1.5*Proj@JJ@Proj-Xs;JL=stf(np.einsum('n,nij->ij',w,L));PL=stf(np.einsum('n,n,ni,nj->ij',w,np.trace(L,axis1=1,axis2=2),n,n))
 ang=dict(source_J=rel(J,4*S/15),source_P=rel(Pm,-8*S/15),collision_J=rel(JL,-.3*J),collision_P=rel(PL,-Pm-J/5));assert max(ang.values())<1e-12
 # Verify tracefree and finite.
 assert np.max(abs(np.trace(s,axis1=1,axis2=2)))<1e-12
 out=dict(cases=cases,base_vig_refinement=rel(base,base2),base_vig_vs_exact=rel(base2,base_ref),response_refinement=rel(arr['vig_1_response'],arr['vig_2_response']),response_vig_vs_exact=rel(arr['vig_2_response'],arr['exact_2_response']),H_vig_vs_exact=rel(arr['vig_2_Hfrac'],arr['exact_2_Hfrac']),frame_max_diff=float(np.max(np.linalg.norm(arr['Ddiff'],axis=(1,2)))),frame_det_defect=float(deterr),angular_checks=ang,damped_calls=M.calls,damped_refused=M.refused,max_moment_relative_width=M.width,source_sha=sha(ref),gas_sha=sha(W/'finite_constraint/PAIRED.npz'),vigilode_sha=sha(D/'VIG_ID.json'),seconds=time.monotonic()-start,scope='actual accepted baseline gas/geometry clock and C4W gas finite response, first-order anisotropy Thomson J/P, defect-corrected relative shear/H with remaining physical stress held fixed. Not full autonomous Einstein-Boltzmann or retarded coupled update.')
 np.savez_compressed(D/'FEEDBACK.npz',**arr);(D/'FEEDBACK.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n');print(json.dumps(out,indent=2),flush=True)
if __name__=='__main__':main()
