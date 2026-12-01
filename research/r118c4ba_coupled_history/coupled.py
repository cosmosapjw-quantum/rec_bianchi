"""Actual C4AL fixed-T, fixed-geometry coupled root and retarded weak-window tangent."""
from pathlib import Path
import json,hashlib,time,math,sys,importlib.util
import numpy as np
from scipy.constants import h,k,c,e
from scipy.interpolate import CubicSpline,PchipInterpolator
from scipy.linalg import lu_factor,lu_solve,solve
from scipy.optimize import brentq
from numpy.polynomial.legendre import leggauss,legval,legvander
from dataclasses import replace
from copy import copy
from types import SimpleNamespace
from weak_math import C as LEG,M as INV,moment_to_coeff,event_map,weak_forward
from coupled_math import schur,active_jac
D=Path(__file__).resolve().parent;R=D.parent;P=R/'r118c4al_geometric_owner';Y=R/'r118c4y_physical_owner';AZ=R/'r118c4az_weak_history';AY=R/'r118c4ay_causal_transpose'
B=Path.home()/'worktrees/bass-r109-native-20261124/research'
sys.path.insert(0,str(AY));from history_response import Local
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def put(p,z):Path(p).write_text(json.dumps(z,indent=2,allow_nan=False)+'\n')
def rel(a,b):return float(np.linalg.norm(a-b)/max(np.linalg.norm(a),np.linalg.norm(b),1e-300))
def sumld(v):return float(np.sum(np.asarray(v,dtype=np.longdouble),dtype=np.longdouble))
class Problem:
 def __init__(self):
  z=importlib.util.spec_from_file_location('original_center',P/'center.py');self.z=importlib.util.module_from_spec(z);z.loader.exec_module(self.z);z0=self.z;self.m0=m0=z0.m0
  self.archive=P/'center_match_geo_event_joint_16_1773_fixed_s1.npz';self.hist=hist=np.load(self.archive);base=np.load(Y/'physical_updated.npz');geo=np.load(Y/'PHYSICAL2.npz')
  prior=json.loads((AZ/'WEAK.json').read_text());assert prior['source_sha'][str(self.archive.relative_to(R))]==sha(self.archive)
  for p,hh in prior['source_sha'].items():assert sha(R/p)==hh
  self.he=he=hist['u'];self.gas=gas=base['y'];assert np.array_equal(he,base['u']) and np.array_equal(he,geo['u'])
  self.ctx=ctx=m0.context(128);ctx.v=np.stack([np.interp(he,ctx.he,ctx.v[:,j]) for j in range(ctx.v.shape[1])],axis=1);ctx.he=he
  sh=CubicSpline(he,geo['base_S'],axis=0);hh=CubicSpline(he,np.log(geo['base_h']));cc=copy(ctx);cc.clock=SimpleNamespace(S=lambda u:-.5*ctx.clock.S(u) if u<he[0] else sh(u))
  self.m=m0.Map(cc,1.);self.G=m0.Graph(ctx);self.H=lambda u:np.exp(hh(u))*2.1842852410855023e-18
  self.nr=ctx.nr;self.src=np.asarray(ctx.src,int);self.FS=z0.FS;self.x=x=hist['x'];self.nu=np.load(R/'r118c4ab_owner_decomposition/OWNERS.npz')['nu'];self.E=E=ctx.tab.energy_eV
  self.nu_c=m0.nd.E21_EV*e/h;self.freq=np.r_[self.nu[z0.I],self.nu_c];self.En=np.insert(E[100:180],40,m0.nd.E21_EV)
  bind=json.loads((B/'r118c4aa_calibrated_source/SOURCE_BINDING.json').read_text());self.states=st=sorted(bind['states'][1:],key=lambda r:r['T']);self.Ts=Ts=np.array([v['T'] for v in st])
  self.X=PchipInterpolator(he,gas[:,0]);self.Tm=PchipInterpolator(he,gas[:,1]*3000);self.dTm=self.Tm.derivative()
  self.K=[];self.Es=[];self.paths={}
  for state in st:
   p=B/'r118c4ak_angular_goal/joint'/state['name']/'EVENT.npz';self.paths[str(p)]=sha(p);q=np.load(p)
   self.nu0=nu0=float(q['nu0']);self.coef=coef=float(q['dnu'])/np.sqrt(state['T'])
   den=float(q['z0'])*8*np.pi*nu0**2*float(q['dnu'])/c**3*float(q['neutral']);a=-q['S16']/den;np.fill_diagonal(a,0);self.K.append(a);self.Es.append(q['E16']/den)
  v0=next(v for v in st if v['index']==0);self.nh0=v0['nHI']/(1-v0['x'])*np.exp(3*he[0]);self.Tr0=v0['Tr']*np.exp(he[0]);self.scale=8*np.pi*nu0**2*coef*np.sqrt(self.Tm(he[0]))/c**3/(self.nh0*np.exp(-3*he[0]))*1e-17
  self.faces=faces=np.r_[x[0],(x[:-1]+x[1:])/2,x[-1]];q,w=leggauss(12);self.v=(faces[:-1]+faces[1:])[:,None]/2+np.diff(faces)[:,None]*q/2;self.wt=np.diff(faces)[:,None]*w/2
  self.gl,self.gw=leggauss(5)
 def fields(self,t,xlive):
  T=float(self.Tm(t));d=self.coef*np.sqrt(T);nh=self.nh0*np.exp(-3*t);tr=self.Tr0*np.exp(-t);nu0=self.nu0;phase=8*np.pi*nu0**2*d/c**3/nh/self.scale;Hf=self.H(t);Ts=self.Ts;v=self.v;wt=self.wt;faces=self.faces
  j=min(len(Ts)-2,max(0,int(np.searchsorted(Ts,T)-1)));f=(T-Ts[j])/(Ts[j+1]-Ts[j]);assert -1e-12<=f<=1+1e-12
  C=((1-f)*self.K[j]+f*self.K[j+1])*(nh*(1-xlive)/Hf);Erow=((1-f)*self.Es[j]+f*self.Es[j+1])*(nh*(1-xlive)/Hf);me=wt*(1+d*v/nu0)**2;zr=np.exp(-h*d*v/(k*T));gg=me.sum(1);pi=(me*zr).sum(1)
  f0=np.exp(-h*(nu0+d*v)/(k*tr));z=np.expm1(h*d*v/k*(1/T-1/tr));a0=phase*np.exp(-h*nu0/(k*tr));ar=(me*zr*(z+f0)/(1-f0)).sum(1)/pi;pref=a0*pi*(1+ar);speed=nu0/d+faces*(1+.5*float(self.dTm(t))/T);rate=speed[:-1]*(1+d*faces[:-1]/nu0)**2/gg
  return C,Erow,pi,gg,pref,a0*ar,rate,d,phase,speed[-1]*(1+d*faces[-1]/nu0)**2*phase
 def owner(self,u,xx,T,J,ms):
  z0=self.z;m0=self.m0;Q,_=self.G.graph(T,'wide');q,_=z0.geo_mask(Q,self.En,self.nu0,self.coef*np.sqrt(T),self.x[0],self.x[-1]);a,w=self.m.state(u)
  off,ss=m0.populate(replace(self.ctx.model,H=self.H(u)),z=np.expm1(-u),xHII=xx,xe=xx,Tm_K=T,incoming_virtual=self.ctx.zero[:311],incoming_lyman=self.ctx.zero[311:],Q=q)
  f0,f1,end,*_=z0.affine_block(ss,off,a,w,J,ms)
  return f0,f1,end,(ss,off,a,w)
 def moments(self,i,A):
  l,r=self.he[i-1:i+1];dt=r-l;U=self.m.mom3(i,l,r,A)
  for t,w in zip(self.gl,self.gw):
   f=(t+1)/2;u=l+dt*f;R0=self.m.t(u)-(u-self.ctx.lr);bb=self.m0.p._planck_difference(self.ctx.ef[None,:]/(self.m0.p.KB_NATIVE_EV_K*self.ctx.model.tcmb0_K*np.exp(-u)),R0)
   for k0 in range(5):U[k0]+=w/2*bb*f**k0
  return U
 def blue(self,i,A,start):
  l,r=self.he[i-1:i+1];u=(l+r)/2;d=self.coef*np.sqrt(self.Tm(u));face=self.nu0+21.25*d;j=int(np.searchsorted(self.nu,face));delay=np.log(self.nu[j]/face)
  tt=np.array([g(f(u)-delay) for f,g in zip(self.m.f,self.m.g)]);assert np.all(tt<l) and np.isfinite(tt).all()
  _,w=self.m.state(u);before=tt<self.he[0];k0=np.clip(np.searchsorted(self.he,tt,side='right')-1,0,len(A)-1);q0=2*(tt-self.he[k0])/(self.he[k0+1]-self.he[k0])-1
  dep=np.array([legval(q0[k],A[k0[k],k,j]) if not before[k] else 0. for k in range(self.nr)])
  zr=h*face/(k*self.ctx.model.tcmb0_K*np.exp(-u));plan=self.m0.p._planck_difference(np.full(self.nr,zr),tt-(u-delay));assert np.all(dep+plan+1/np.expm1(zr)>0)
  use=(k0>=start)&~before;rr=np.flatnonzero(use);weights=w[rr,None]*legvander(q0[rr],6)
  assert np.all(k0[rr]<i-1)
  return float(w@(dep+plan)),(k0[rr]-start,rr,j,weights)
 def blue_action(self,A,b):
  j,r,c,w=b;return float(np.sum(w*A[j,r,c]))
 def block(self,i,xp,xn,J,yp,blue,details=False):
  l,r=self.he[i-1:i+1];mid=(l+r)/2;dt=r-l;F0=np.zeros(9);F1=np.zeros((9,9));blocks=[];x=self.x;FS=self.FS;scale=self.scale
  for j,u in enumerate([l,mid,r]):
   f=j/2;yy=(1-f)*self.gas[i-1]+f*self.gas[i];xx=(1-f)*xp+f*xn
   a,b,end,fac=self.owner(u,xx,yy[1]*3000,J[:,j],self.m0.mass[:,j]);F0+=a;F1+=b;blocks.append((end,fac))
  C,Erow,pi,gg,pref,ar,rate,d,phase,bfac=self.fields(mid,(xp+xn)/2);P0=self.z.hats(x,(self.freq-self.nu0)/d);V=P0.T/(phase*gg*FS)[None,:];bl=bfac*blue
  L=C/pi[None,:];np.fill_diagonal(L,-L.sum(0));L[np.arange(len(x)-1),np.arange(1,len(x))]+=rate[1:];L[np.arange(len(x)),np.arange(len(x))]-=rate;Aatom=P0@F1@V/scale;L+=Aatom
  s0=(C*(ar[None,:]-ar[:,None])).sum(1)+P0@F0/scale;s0[-1]+=bl;M=np.eye(len(x))-dt*L;ix=int(np.argmax(pi));sumrow=np.ones(len(x))-dt*Aatom.sum(0);sumrow[0]+=dt*rate[0];M[ix]=sumrow
  rhs=yp+dt*s0;rhs[ix]=math.fsum(yp)+dt*(math.fsum(F0)/scale+bl);LU=lu_factor(M,check_finite=False);y=lu_solve(LU,rhs,check_finite=False)
  def act(y):
   f=V@y;F=F0+F1@f;ac=ar+y/pi;flux=C*(ac[None,:]-ac[:,None]);co=flux.sum(1);ad=-rate*y;ad[:-1]+=rate[1:]*y[1:];ad[-1]+=bl;at=P0@F/scale
   return f,F,flux,co,ad,at
  for _ in range(2):
   f,F,flux,co,ad,at=act(y);rr=yp+dt*(co+ad+at)-y;rr[ix]=math.fsum(yp-y)+dt*(math.fsum(at)+bl-rate[0]*y[0]);y+=lu_solve(LU,rr,check_finite=False)
  f,F,flux,co,ad,at=act(y);full=self.fields(r,xn)[4]+y
  if min(full)<=0 or not np.isfinite(full).all():raise ValueError('NONPOSITIVE_STOCK')
  O=np.zeros((3,self.nr,314));gf=0.;kin=0.;kinv=[]
  for j,(end,fac) in enumerate(blocks):
   o,ggf,_,ff,rv,vv,*_=end(f);O+=o;gf+=ggf
   if details:
    zkin,z2=self.z.stage_kinetic(self.ctx.model.table,fac[0],self.m0.mass[0,j],rv);kin+=zkin;kinv.append(z2.tolist())
  result=dict(y=y,O=O/FS,gf=float(gf),res=float(xn-xp-dt*gf),f=f,F=F,minimum=float(min(full)))
  if details:result.update(LU=LU,M=M,V=V,P0=P0,ix=ix,dt=dt,bfac=bfac,locals=[Local(self.z,*fac) for _,fac in blocks],recoil=float(dt*.5*np.sum((x[:,None]-x[None,:])*flux)*h*d/e*scale),kinetic=kin*dt,kinetic_channels=kinv)
  return result
 def fr(self,i):return 1/np.expm1(self.E/(self.m0.p.KB_NATIVE_EV_K*self.ctx.model.tcmb0_K*np.exp(-self.he[i])))
 def reconstruct(self,i,O):return self.m0.reconstruct(O*self.FS,self.fr(i))
 def partial(self,i,xp,xn,J,yp,bl,key,ep):
  a=self.block(i,xp+ep*(key=='p'),xn+ep*(key=='n'),J,yp,bl);b=self.block(i,xp-ep*(key=='p'),xn-ep*(key=='n'),J,yp,bl)
  return {k:(a[k]-b[k])/(2*ep) for k in ['y','O','gf']}
 def history_action(self,rec,dy,U,db):
  b=rec['base'];mass=self.m0.mass;J=np.einsum('kjm,mrc->kjrc',self.m0.L,U);loc=b['locals'];dt=b['dt'];P=b['P0'];ix=b['ix'];V=b['V'];FS=self.FS
  F=np.zeros(9)
  for j,l in enumerate(loc):
   _,z=l.apply(np.zeros(9),J[0,j],True);F+=l.Fpop@z*FS
  dblue=b['bfac']*FS*db
  rhs=dy+dt*P@F/self.scale;rhs[-1]+=dt*dblue;rhs[ix]=math.fsum(dy)+dt*(math.fsum(F)/self.scale+dblue)
  y=lu_solve(b['LU'],rhs,check_finite=False)
  for _ in range(2):y+=lu_solve(b['LU'],rhs-b['M']@y,check_finite=False)
  ff=V@y;O=np.zeros((3,self.nr,314));gf=0.
  for j,l in enumerate(loc):
   for k0 in range(3):
    o,z=l.apply(mass[k0,j]*ff,J[k0,j],True);O[k0]+=o
    if k0==0:gf+=float(l.Gpop@z*FS)
  return y,O,gf
 def reconstruct_deriv(self,rec,dO):
  co=moment_to_coeff(dO)
  for rr,ch,J in rec['active_jac']:
   co[rr,ch]=J@dO[:,rr,ch]
  return co
 def thermal(self,rec):
  i=rec['i'];b=rec['base'];l,r=self.he[i-1:i+1];mid=(l+r)/2;dt=r-l;xp,xn=rec['xp'],rec['xn'];tp,tn=self.hist['gas_T'][i-1:i+1]/3000
  Cg=1+self.ctx.model.f_he+(xp+xn)/2;KT=1.5*k*3000/e;Trl=self.Tr0*np.exp(-l)/3000;Trr=self.Tr0*np.exp(-r)/3000;Trm=self.Tr0*np.exp(-mid)
  Bc=self.m0.p.COMPTON_GAMMA_PER_T4_S_INV_K4*Trm**4/self.H(mid)*((xp+xn)/2)/Cg
  # Stable exact damped moments in scaled theta. Use original pinned VigilODE ABI if present.
  spec=json.loads((P/'SOURCE_ID.json').read_text());abi=Path(spec['abi_path'])
  if abi.is_file() and sha(abi)==spec['abi_sha']:
   vig=self.z.Moments();p0,it0=vig.step(tp,Bc,dt,Trl,Trr);vm=vig.get(2+Bc,dt,0);wm=vig.get(2+Bc,dt,1);backend='pinned VigilODE ABI'
  else:
   from scipy.special import hyp1f1
   lam=2+Bc;v=[dt**(j+1)*float(hyp1f1(1,j+2,-lam*dt))/math.factorial(j+1) for j in range(3)]
   slope=Bc*(Trr-Trl)/dt;p0=[np.exp(-lam*dt)*tp+v[0]*Bc*Trl+v[1]*slope];it0=[v[0]*tp+v[1]*Bc*Trl+v[2]*slope];vm,wm=v[:2];backend='analytic phi moments (ABI unavailable, no external mutation)'
  Eg=b['recoil'];part=KT*.5*(tp+tn)*(xn-xp);capture=b['kinetic'];du=KT*((1+self.ctx.model.f_he+xn)*tn-(1+self.ctx.model.f_he+xp)*tp)
  rows=[]
  for mode,owned in [('no_particle_owner',0.),('capacity_owner',part),('effective_capture',capture)]:
   force=-(Eg+part-owned)/(KT*Cg*dt);pred=float(p0[0])+force*vm;integ=float(it0[0])+force*wm
   comp=KT*Cg*Bc*(dt*(Trl+Trr)/2-integ);adi=2*KT*Cg*integ
   rows.append(dict(mode=mode,theta_residual=float(tn-pred),temperature_residual_K=float((tn-pred)*3000),energy_residual_eV_H=float(du-comp+adi+Eg-owned),owned_energy_eV_H=float(owned)))
  return dict(step=i,backend=backend,recoil_eV_H=Eg,capacity_eV_H=float(part),capture_eV_H=capture,rows=rows)
def main():
 t0=time.monotonic();p=Problem();he=p.he;hist=p.hist;N=1503;A=np.zeros((N,p.nr,314,7));wins=[(910,941),(1472,1503)];data={a:[] for a,b in wins};keys=[];maxgas=0.;maxsource=0.;therm=[]
 for i in range(1,N+1):
  U=p.moments(i,A);J=np.einsum('kjm,mrc->kjrc',p.m0.L,U);ff=hist['source'][i-1,9:]/p.FS;xp,xn=hist['gas_x'][i-1:i+1];Tp,Tn=hist['gas_T'][i-1:i+1]
  O=np.zeros((3,p.nr,314));gf=0.;src=np.zeros(9);l,r=he[i-1:i+1];mid=(l+r)/2
  for j,u in enumerate([l,mid,r]):
   f=j/2;xx=(1-f)*xp+f*xn;T=((1-f)*(Tp/3000)+f*(Tn/3000))*3000
   _,_,end,_=p.owner(u,xx,T,J[:,j],p.m0.mass[:,j]);ans=end(ff);O+=ans[0];gf+=ans[1];src+=ans[3]
  maxgas=max(maxgas,abs(xn-xp-(r-l)*gf));maxsource=max(maxsource,rel(src,hist['source'][i-1,:9]))
  co,ls,mi=p.m0.reconstruct(O,p.fr(i));A[i-1]=co
  for ls0 in ls:keys.append([i,int(ls0[0]),int(ls0[1])])
  for a,b in wins:
   if not a<=i<=b:continue
   bl,bmap=p.blue(i,A,a-1);emap=event_map(p.m,he,i,a-1);yp=hist['dy'][i-1];base=p.block(i,xp,xn,J,yp,bl,True)
   # Actual eliminated solve must reproduce native accepted y, source and outgoing.
   errs=[rel(base['y'],hist['dy'][i]),rel(base['f'],ff),rel(base['O'],O/p.FS),abs(base['res'])]
   assert max(errs[:3])<1e-7 and errs[3]<1e-11,(i,errs)
   q1=p.partial(i,xp,xn,J,yp,bl,'p',1e-6);q2=p.partial(i,xp,xn,J,yp,bl,'n',1e-6)
   # Independently verify derivative stencil at half spacing, preserve any lack of agreement.
   p2=p.partial(i,xp,xn,J,yp,bl,'p',5e-7);n2=p.partial(i,xp,xn,J,yp,bl,'n',5e-7)
   dcheck=[rel(q1['y'],p2['y']),rel(q2['y'],n2['y']),rel(q1['O'],p2['O']),rel(q2['O'],n2['O'])]
   acts=[]
   for ls0 in ls:
    rr,ch=map(int,ls0[:2]);low=LEG@O[:,rr,ch];fr=p.fr(i)[ch];low[0]+=fr;sc=max(np.max(abs(low)),fr);idx=int(np.argmax(abs(low)));ds=np.zeros(3)
    if abs(low[idx])>fr:ds[idx]=np.sign(low[idx])
    # Actual AZ active LP support [1] at grid -1 corresponds to a4 only.
    pred=-np.array([1.,-1.,1.])@low+1e-10*sc
    assert abs(pred-co[rr,ch,4])<1e-8*sc and np.max(abs(co[rr,ch,[3,5,6]]))<1e-12*sc
    acts.append((rr,ch,active_jac(LEG,np.array([1.,-1.,1.]),ds,1e-10)))
   rec=dict(i=i,xp=xp,xn=xn,J=J,yp=yp,blue=bl,bmap=bmap,emap=emap,base=base,p=q1,n=q2,active_jac=acts,co=co/p.FS,base_err=errs,derivative_check=dcheck,active_keys=[[rr,ch] for rr,ch,_ in acts])
   data[a].append(rec)
   if i in [1472,1488,1503]:therm.append(p.thermal(rec))
  if i%128==0 or i in [918,919,941,1503]:print('PREFIX',i,'seconds',time.monotonic()-t0,'gas',maxgas,'source',maxsource,'keys',keys,flush=True)
 assert np.array_equal(np.asarray(keys),hist['limits'][:,:3].astype(int))
 assert maxgas<1e-11 and maxsource<1e-6
 rng=np.random.default_rng(1729);out=[];raw={}
 for a,b in wins:
  K=b-a+1;rr=data[a];assert len(rr)==K
  # Perturb initial accepted continuum stock and gas by a common dimensionless amplitude.
  dx0=1e-3;dy0=.01*hist['dy'][a-1]*np.cos(np.linspace(0,3,len(p.x)))
  DX=[dx0];DY=[dy0.copy()];DA=np.zeros((K,p.nr,314,7))
  base_err=[];checks=[];denoms=[]
  for j,r0 in enumerate(rr):
   U=weak_forward(DA,r0['emap'],p.src,p.nr);bl=p.blue_action(DA,r0['bmap'])
   y0,o0,g0=p.history_action(r0,DY[-1],U,bl);dt=r0['base']['dt'];qp,qn=r0['p'],r0['n'];xp=DX[-1]
   den=1-dt*qn['gf'];rhs=xp+dt*(g0+qp['gf']*xp)
   yn,xn=schur(y0+qp['y']*xp,qn['y'],rhs,den)
   oo=o0+qp['O']*xp+qn['O']*xn;DA[j]=p.reconstruct_deriv(r0,oo);DX.append(float(xn));DY.append(yn);denoms.append(float(den))
   base_err.append(r0['base_err']);checks.append(r0['derivative_check'])
  DX=np.array(DX);DY=np.array(DY);assert np.isfinite(DA).all()
  # True nonlinear coupled recurrence with fixed prewindow history, actual GL5 donor and blue maps.
  def nonlinear(eps):
   yp=hist['dy'][a-1]+eps*dy0;xp=hist['gas_x'][a-1]+eps*dx0;xx=[xp];yy=[yp.copy()];ca=np.zeros_like(DA);active=[];resmax=0.;minimum=1e100
   for j,r0 in enumerate(rr):
    i=r0['i'];u=weak_forward(ca,r0['emap'],p.src,p.nr);J=r0['J']+p.FS*np.einsum('kjm,mrc->kjrc',p.m0.L,u);blue=r0['blue']+p.FS*p.blue_action(ca,r0['bmap'])
    def evaluate(x):return p.block(i,xp,x,J,yp,blue)
    # Same scalar native root, now the continuum photon equation is eliminated on every trial.
    xref=r0['xn'];root=brentq(lambda x:evaluate(x)['res'],max(1e-8,xref-.002),min(1-1e-8,xref+.002),xtol=5e-15,rtol=1e-14)
    z=evaluate(root);co,ls,mi=p.reconstruct(i,z['O']);ca[j]=co/p.FS-r0['co'];active.extend([[i,int(v[0]),int(v[1])] for v in ls])
    resmax=max(resmax,abs(z['res']));minimum=min(minimum,z['minimum']);xp=root;yp=z['y'];xx.append(xp);yy.append(yp.copy())
   return np.array(xx),np.array(yy),ca,active,resmax,minimum
  rows=[]
  expected=[[r0['i'],rr0,ch] for r0 in rr for rr0,ch in r0['active_keys']]
  for ep in [1e-3,2.5e-4]:
   minus=nonlinear(-ep);plus=nonlinear(ep)
   fd=[(plus[i]-minus[i])/(2*ep) for i in range(3)]
   rec=dict(eps=ep,gas_relative=rel(fd[0],DX),stock_relative=rel(fd[1],DY),history_relative=rel(fd[2],DA),gas_endpoint_fd=float(fd[0][-1]),gas_endpoint_tangent=float(DX[-1]),active_minus=minus[3],active_plus=plus[3],active_baseline=expected,same_active_sets=minus[3]==plus[3]==expected,max_root=max(minus[4],plus[4]),min_stock=min(minus[5],plus[5]))
   rows.append(rec);print('WINDOW',a,b,rec,flush=True)
   if ep==2.5e-4:raw[f'w{a}_fd_x']=fd[0];raw[f'w{a}_fd_y']=fd[1];raw[f'w{a}_fd_A']=fd[2]
  out.append(dict(window=[a,b],steps=K,base_max=np.max(np.array(base_err),axis=0).tolist(),stencil_max=np.max(np.array(checks),axis=0).tolist(),min_abs_schur=min(abs(x) for x in denoms),active_cells=len(expected),initial_dx=dx0,fd=rows))
  raw[f'w{a}_dx']=DX;raw[f'w{a}_dy']=DY;raw[f'w{a}_dA']=DA;raw[f'w{a}_denom']=np.array(denoms)
 np.savez_compressed(D/'COUPLED.npz',**raw)
 put(D/'COUPLED.json',dict(scope='Actual original C4AL fixed T and geometry; coupled eliminated native photon/gas root, exact weak-history propagation and active LP branch derivative, nonlinear same-window centered validation. No full moving geometry or thermal root.',prefix_steps=N,active_keys=keys,max_gas_residual=maxgas,max_source_relative=maxsource,windows=out,thermal=therm,archive_sha=sha(p.archive),source_sha=sha(P/'center.py'),graph_sha=p.paths,raw_sha=sha(D/'COUPLED.npz'),seconds=time.monotonic()-t0))
 print('DONE',out,therm,flush=True)
if __name__=='__main__':main()
