"""Actual thermal-coupled root on late accepted prefix; physical table bounds, no extrapolation."""
from pathlib import Path
import sys,time,json,math,numpy as np
from scipy.constants import h,k,c,e
from scipy.linalg import lu_factor,lu_solve
from scipy.optimize import brentq
from numpy.polynomial.legendre import legval
D=Path(__file__).resolve().parent;Y=D.parent/'r118c4ba_coupled_history'
sys.path.insert(0,str(Y))
from coupled import Problem,sha,put,rel
from thermal_math import thermal_balance
class HotProblem(Problem):
 def live_fields(self,t,xlive,T,dT):
  T=float(T);d=self.coef*np.sqrt(T);nh=self.nh0*np.exp(-3*t);tr=self.Tr0*np.exp(-t);nu0=self.nu0;phase=8*np.pi*nu0**2*d/c**3/nh/self.scale;Hf=self.H(t);Ts=self.Ts;v=self.v;wt=self.wt;faces=self.faces
  j=min(len(Ts)-2,max(0,int(np.searchsorted(Ts,T)-1)));f=(T-Ts[j])/(Ts[j+1]-Ts[j]);assert -1e-12<=f<=1+1e-12
  C=((1-f)*self.K[j]+f*self.K[j+1])*(nh*(1-xlive)/Hf);Erow=((1-f)*self.Es[j]+f*self.Es[j+1])*(nh*(1-xlive)/Hf);me=wt*(1+d*v/nu0)**2;zr=np.exp(-h*d*v/(k*T));gg=me.sum(1);pi=(me*zr).sum(1)
  f0=np.exp(-h*(nu0+d*v)/(k*tr));z=np.expm1(h*d*v/k*(1/T-1/tr));a0=phase*np.exp(-h*nu0/(k*tr));ar=(me*zr*(z+f0)/(1-f0)).sum(1)/pi;pref=a0*pi*(1+ar);speed=nu0/d+faces*(1+.5*float(dT)/T);rate=speed[:-1]*(1+d*faces[:-1]/nu0)**2/gg
  return C,Erow,pi,gg,pref,a0*ar,rate,d,phase,speed[-1]*(1+d*faces[-1]/nu0)**2*phase
 def live_blue(self,i,A,Tmid):
  l,r=self.he[i-1:i+1];u=(l+r)/2;d=self.coef*np.sqrt(Tmid);face=self.nu0+21.25*d;j=int(np.searchsorted(self.nu,face));delay=np.log(self.nu[j]/face)
  tt=np.array([g(f(u)-delay) for f,g in zip(self.m.f,self.m.g)]);assert np.all(tt<l) and np.isfinite(tt).all()
  _,w=self.m.state(u);before=tt<self.he[0];k0=np.clip(np.searchsorted(self.he,tt,side='right')-1,0,len(A)-1);q0=2*(tt-self.he[k0])/(self.he[k0+1]-self.he[k0])-1
  dep=np.array([legval(q0[k],A[k0[k],k,j]) if not before[k] else 0. for k in range(self.nr)])
  zr=h*face/(k*self.ctx.model.tcmb0_K*np.exp(-u));plan=self.m0.p._planck_difference(np.full(self.nr,zr),tt-(u-delay));assert np.all(dep+plan+1/np.expm1(zr)>0)
  return float(w@(dep+plan)),dict(channel=j,delay=float(delay),min_retarded=float(tt.min()),max_retarded=float(tt.max()),donor_min=int(k0.min()),donor_max=int(k0.max()))
 def live_block(self,i,xp,xn,tp,tn,J,yp,A,mode):
  l,r=self.he[i-1:i+1];mid=(l+r)/2;dt=r-l;F0=np.zeros(9);F1=np.zeros((9,9));blocks=[];x=self.x;FS=self.FS;scale=self.scale
  Tmid=1500*(tp+tn);dT=3000*(tn-tp)/dt;blue,binfo=self.live_blue(i,A,Tmid)
  for j,u in enumerate([l,mid,r]):
   f=j/2;yy=(1-f)*self.gas[i-1]+f*self.gas[i];xx=(1-f)*xp+f*xn
   a,b,end,fac=self.owner(u,xx,3000*((1-f)*tp+f*tn),J[:,j],self.m0.mass[:,j]);F0+=a;F1+=b;blocks.append((end,fac))
  C,Erow,pi,gg,pref,ar,rate,d,phase,bfac=self.live_fields(mid,(xp+xn)/2,Tmid,dT);P0=self.z.hats(x,(self.freq-self.nu0)/d);V=P0.T/(phase*gg*FS)[None,:];bl=bfac*blue
  L=C/pi[None,:];np.fill_diagonal(L,-L.sum(0));L[np.arange(len(x)-1),np.arange(1,len(x))]+=rate[1:];L[np.arange(len(x)),np.arange(len(x))]-=rate;Aatom=P0@F1@V/scale;L+=Aatom
  s0=(C*(ar[None,:]-ar[:,None])).sum(1)+P0@F0/scale;s0[-1]+=bl;M=np.eye(len(x))-dt*L;ix=int(np.argmax(pi));sumrow=np.ones(len(x))-dt*Aatom.sum(0);sumrow[0]+=dt*rate[0];M[ix]=sumrow
  rhs=yp+dt*s0;rhs[ix]=math.fsum(yp)+dt*(math.fsum(F0)/scale+bl);LU=lu_factor(M,check_finite=False);y=lu_solve(LU,rhs,check_finite=False)
  def act(y):
   f=V@y;F=F0+F1@f;ac=ar+y/pi;flux=C*(ac[None,:]-ac[:,None]);co=flux.sum(1);ad=-rate*y;ad[:-1]+=rate[1:]*y[1:];ad[-1]+=bl;at=P0@F/scale
   return f,F,flux,co,ad,at
  for _ in range(2):
   f,F,flux,co,ad,at=act(y);rr=yp+dt*(co+ad+at)-y;rr[ix]=math.fsum(yp-y)+dt*(math.fsum(at)+bl-rate[0]*y[0]);y+=lu_solve(LU,rr,check_finite=False)
  f,F,flux,co,ad,at=act(y);full=self.live_fields(r,xn,3000*tn,dT)[4]+y
  if min(full)<=0 or not np.isfinite(full).all():raise ValueError('NONPOSITIVE_STOCK')
  O=np.zeros((3,self.nr,314));gf=0.;kin=0.;kinv=[]
  for j,(end,fac) in enumerate(blocks):
   o,ggf,_,ff,rv,vv,*_=end(f);O+=o;gf+=ggf
   if True:
    zkin,z2=self.z.stage_kinetic(self.ctx.model.table,fac[0],self.m0.mass[0,j],rv);kin+=zkin;kinv.append(z2.tolist())

  Eg=float(dt*.5*np.sum((x[:,None]-x[None,:])*flux)*h*d/e*scale);KT=1.5*k*3000/e;part=KT*.5*(tp+tn)*(xn-xp);owned=part if mode=='capacity' else self.eta*dt*kin if mode=='capture' else 0.
  z=thermal_balance(xp,xn,tp,tn,dt,self.Tr0*np.exp(-l)/3000,self.Tr0*np.exp(-r)/3000,self.Tr0*np.exp(-mid),self.H(mid),Eg,owned,self.ctx.model.f_he,self.m0.p.COMPTON_GAMMA_PER_T4_S_INV_K4)
  dn=math.fsum(y-yp);na=dt*math.fsum(at);nb=dt*(bl-rate[0]*y[0]);nr=abs(dn-na-nb)/max(abs(na)+abs(nb)+np.sum(abs(y-yp)),1e-300)
  ec=dt*.5*np.sum((x[:,None]-x[None,:])*flux);ea=dt*math.fsum(x*at);ed=dt*math.fsum(x*ad);er=abs(math.fsum(x*(y-yp))-ea-ed-ec)/max(abs(ea)+abs(ed)+abs(ec),1e-300)
  assert max(nr,er)<1e-5
  return dict(y=y,O=O/FS,gf=float(gf),res=float(xn-xp-dt*gf),f=f,F=F,minimum=float(min(full)),thermal=z,kinetic=float(kin*dt),kinetic_channels=kinv,number_ledger=float(nr),energy_ledger=float(er),blue=binfo)

 def domain(self,i,tp):
  l,r=self.he[i-1:i+1];mid=(l+r)/2;lo=max(min(self.Ts)/3000,2*min(self.Ts)/3000-tp)
  hi=min(max(self.Ts)/3000,self.Tr0*np.exp(-r)/3000,2*self.Tr0*np.exp(-mid)/3000-tp)*(1-1e-12)
  assert min(self.Ts)<=3000*tp<=max(self.Ts) and 3000*tp<=self.Tr0*np.exp(-l)+1e-8
  return lo,hi
 def kinetic_audit(self,i,J,ff):
  l,r=self.he[i-1:i+1];mid=(l+r)/2;xp,xn=self.hist['gas_x'][i-1:i+1];Tp,Tn=self.hist['gas_T'][i-1:i+1]
  rows=[]
  for j,u in enumerate([l,mid,r]):
   f=j/2;xx=(1-f)*xp+f*xn;T=(1-f)*Tp+f*Tn
   _,_,end,fac=self.owner(u,xx,T,J[:,j],self.m0.mass[:,j]);ss=fac[0];ans=end(ff);rv=ans[4]
   tab=self.ctx.model.table;tr=ss.Tr_eV;ratio=ss.Tm_eV/tr
   def rate(q):
    z=tab.evaluate(radiation_temperature_eV_rescaled=tr,matter_to_radiation_temperature_ratio=q)
    return np.asarray(z.alpha_m3_s),np.asarray(z.d_alpha_d_Tm_over_Tr_m3_s)
   def K(q):
    a,b=rate(q);return tr*q*(1.5*a+q*b)*1e6
   a,b=rate(ratio);delta=min(1e-6,.2*(1-ratio));assert delta>0
   rows0=[]
   for d0 in [delta,delta/2]:
    ap,bp=rate(ratio+d0);am,bm=rate(ratio-d0);ad=(ap-am)/(2*d0);bd=(bp-bm)/(2*d0)
    kd=tr*(1.5*a+3.5*ratio*b+ratio**2*bd)*1e6;fd=(K(ratio+d0)-K(ratio-d0))/(2*d0)
    rows0.append(dict(h=d0,alpha_derivative_relative=rel(ad,b),K_derivative_relative=rel(kd,fd),K_derivative=kd.tolist(),FD=fd.tolist()))
   kv=K(ratio);ke=K(1.);ae,_=rate(1.);assert np.all(kv>0) and np.all(ke>0) and np.all(ae>0)
   zkin,z2=self.z.stage_kinetic(tab,ss,self.m0.mass[0,j],rv)
   # LTE algebra at represented Saha ratio, pure hydrogen electron assignment as in actual native owner.
   sa=np.longdouble(ss.saha_ratio);xs=2/(1+np.sqrt(1+4/sa));lte=xs*xs-sa*(1-xs)
   scale=max(abs(xs*xs),abs(sa*(1-xs)),np.longdouble(1e-300))
   rows.append(dict(step=i,stage=j,ratio=float(ratio),T_K=float(T),K=kv.tolist(),Ke=ke.tolist(),mean_inverse_eV=(ke/(ae*1e6)).tolist(),effective_kinetic_eV_H_per_u=float(zkin),channels=z2.tolist(),LTE_relative=float(abs(lte)/scale),derivatives=rows0))
  return rows

 def __init__(self,graph=None,hot=True):
  super().__init__();self.eta=1.;self.graph_paths=dict(self.paths);self.hot=hot
  if graph is not None:
   self.K=[];self.Es=[];self.graph_paths={}
   for st in self.states:
    f=Path(graph)/st['name']/'EVENT.npz';z=np.load(f);assert np.array_equal(z['x16'],self.x) and float(z['temperature'])==st['T'] and float(z['neutral'])==st['nHI']
    den=float(z['z0'])*8*np.pi*float(z['nu0'])**2*float(z['dnu'])/c**3*float(z['neutral'])
    C=-z['S16']/den;np.fill_diagonal(C,0);assert C.min()>=0 and np.array_equal(C,C.T)
    self.K.append(C);self.Es.append(z['E16']/den);self.graph_paths[str(f)]=sha(f)
  if hot:
   f=Path.home()/'worktrees/bass-r109-native-20261124/research/r118c4ai_resolution/hot_guard/EVENT.npz';z=np.load(f)
   assert np.array_equal(z['x16'],self.x) and float(z['nu0'])==self.nu0 and float(z['temperature'])>self.Ts[-1]
   den=float(z['z0'])*8*np.pi*float(z['nu0'])**2*float(z['dnu'])/c**3*float(z['neutral']);C=-z['S16']/den;np.fill_diagonal(C,0)
   assert np.array_equal(C,C.T) and np.all(C>=0)
   self.K.append(C);self.Es.append(z['E16']/den);self.Ts=np.r_[self.Ts,float(z['temperature'])];self.graph_paths[str(f)]=sha(f)
 def trial(self,i,xp,tp,yp,A,mode,eta=1.):
  self.eta=eta
  J=np.einsum('kjm,mrc->kjrc',self.m0.L,self.moments(i,A));lo,hi=self.domain(i,tp);cache={};samples=[];calls=0
  def at(tn):
   nonlocal calls
   tn=float(tn)
   if tn in cache:return cache[tn]
   assert lo-1e-13<=tn<=hi+1e-13
   def fn(xn):
    nonlocal calls
    calls+=1;return self.live_block(i,xp,xn,tp,tn,J,yp,A,mode)
   xn=brentq(lambda x:fn(x)['res'],max(1e-8,xp-.002),min(1-1e-8,xp+.002),xtol=5e-15,rtol=1e-14)
   z=fn(xn);assert abs(z['res'])<1e-13
   samples.append(dict(T_K=tn*3000,x=xn,Rtheta=z['thermal']['Rtheta'],energy=z['thermal']['energy'],capture=z['kinetic'],blue=z['blue']))
   cache[tn]=(xn,z);return cache[tn]
  try:
   if not lo<hi:raise ValueError('empty native temperature domain')
   # Try actual archived T and near upper physical boundary first; use lower boundary only if needed.
   t0=max(lo,min(hi,self.hist['gas_T'][i]/3000));at(t0);at(hi)
   if cache[t0][1]['thermal']['Rtheta']*cache[hi][1]['thermal']['Rtheta']>0:
    at(lo)
   pairs=[(u,v) for u,v in zip(sorted(cache),sorted(cache)[1:]) if cache[u][1]['thermal']['Rtheta']*cache[v][1]['thermal']['Rtheta']<=0]
   if not pairs:
    for f in [.25,.5,.75]:at(lo+(hi-lo)*f)
    pairs=[(u,v) for u,v in zip(sorted(cache),sorted(cache)[1:]) if cache[u][1]['thermal']['Rtheta']*cache[v][1]['thermal']['Rtheta']<=0]
   if not pairs:raise ValueError('NO_BRACKET_IN_SAMPLED_NATIVE_DOMAIN')
   tn=brentq(lambda q:at(q)[1]['thermal']['Rtheta'],*pairs[0],xtol=5e-15,rtol=1e-14)
   xn,z=at(tn);co,ls,mi=self.reconstruct(i,z['O']);th=z['thermal']
   assert abs(th['Rtheta'])<5e-12 and abs(th['identity_defect'])<1e-13 and z['minimum']>0
   assert abs(th['energy'])<5e-14 or abs(th['energy'])/max(abs(th['delta_thermal'])+abs(th['compton'])+abs(th['adiabatic'])+abs(th['recoil']),1e-300)<1e-8
   return dict(x=xn,theta=tn,z=z,co=co,limits=ls,calls=calls,domain=[lo*3000,hi*3000]),None
  except (ValueError,AssertionError,FloatingPointError) as exc:
   return None,dict(step=i,reason=repr(exc),domain_K=[lo*3000,hi*3000],samples=samples,block_calls=calls)
def run_lane(label,graph=None,hot=True,mode='capture',N=16,tangent=False):
 p=HotProblem(graph,hot);hist=p.hist;A=np.zeros((N,p.nr,314,7));xp=float(hist['gas_x'][0]);tp=float(hist['gas_T'][0])/3000;yp=hist['dy'][0].copy();xs=[xp];ts=[tp];ys=[yp.copy()];rows=[];failure=None;diff=None
 for i in range(1,N+1):
  old=(xp,tp,yp.copy(),A.copy()) if tangent and i==1 else None
  v,failure=p.trial(i,xp,tp,yp,A,mode)
  if v is None:print('REFUSED',label,failure,flush=True);break
  z=v['z'];th=z['thermal'];xn,tn=v['x'],v['theta']
  if old is not None:
   from tangent_math import implicit
   J0=np.einsum('kjm,mrc->kjrc',p.m0.L,p.moments(i,old[3]));q=np.array([xn,tn])
   def res(q,eta):
    p.eta=eta;zz=p.live_block(i,old[0],q[0],old[1],q[1],J0,old[2],old[3],mode)
    return np.array([zz['res'],zz['thermal']['Rtheta']])
   ds=[]
   for eps in [1e-7,5e-8]:
    M=np.column_stack([(res(q+eps*np.eye(2)[j],1.)-res(q-eps*np.eye(2)[j],1.))/(2*eps) for j in range(2)])
    rhs=(res(q,1.0001)-res(q,.9999))/.0002;du=implicit(M,rhs)
    ds.append(dict(stencil=eps,J=M.tolist(),eta_partial=rhs.tolist(),tangent=du.tolist(),condition=float(np.linalg.cond(M))))
   fds=[]
   for eps in [.001,.00025]:
    a,ea=p.trial(i,*old,mode,1-eps);b,eb=p.trial(i,*old,mode,1+eps)
    if a is None or b is None:fds.append(dict(eps=eps,refusal=[ea,eb]));continue
    fd=(np.array([b['x'],b['theta']])-np.array([a['x'],a['theta']]))/(2*eps)
    fds.append(dict(eps=eps,FD=fd.tolist(),relative=rel(fd,np.array(ds[-1]['tangent']))))
   diff=dict(step=i,parameter='multiplier of actual effective capture energy; not physical parameter',derivatives=ds,FD=fds)
   p.eta=1.
  A[i-1]=v['co'];yp=z['y'];xp=xn;tp=tn;xs.append(xp);ts.append(tp);ys.append(yp.copy())
  rows.append(dict(step=i,x=xp,T_K=3000*tp,Tr_K=p.Tr0*np.exp(-p.he[i]),domain_K=v['domain'],thermal=th,kinetic=z['kinetic'],gas_residual=z['res'],min_stock=z['minimum'],number_ledger=z['number_ledger'],energy_ledger=z['energy_ledger'],blue=z['blue'],calls=v['calls'],limiter_cells=len(v['limits'])))
  print('ROOT',label,i,xp,3000*tp,th['energy'],flush=True)
 raw=dict(x=np.array(xs),T_K=3000*np.array(ts),dy=np.array(ys),history=A[:len(rows)].copy())
 report=dict(label=label,hot=hot,mode=mode,graph_paths=p.graph_paths,archive_sha=sha(p.archive),steps=len(rows),requested=N,status='COMPLETE' if len(rows)==N else 'REFUSED',rows=rows,refusal=failure,tangent=diff)
 return report,raw
def main():
 import argparse
 ap=argparse.ArgumentParser();ap.add_argument('--bass-graph',type=Path);ap.add_argument('--label',default='native');ap.add_argument('--out',type=Path,default=D);args=ap.parse_args()
 start=time.monotonic();rows=[];raw={}
 if args.bass_graph:
  specs=[(args.label,args.bass_graph,True,'capture',False)]
 else:specs=[('capacity',None,False,'capacity',False),('capture_capped',None,False,'capture',False),('capture_hot',None,True,'capture',True),('no_owner_hot',None,True,'no_owner',False)]
 for label,graph,hot,mode,tan in specs:
  j,z=run_lane(label,graph,hot,mode,16,tan);rows.append(j);raw.update({label+'_'+k:v for k,v in z.items()})
  put(args.out/(label.upper()+'_LANE.json'),j)
 np.savez_compressed(args.out/'HOT.npz',**raw)
 put(args.out/'HOT.json',dict(scope='Actual original initial 16-step photon/gas/thermal root, original table and fixed external geometry; optional existing hot guard snapshot; live retarded history. Not complete kinetic provider or entire evolution.',rows=rows,raw_sha=sha(args.out/'HOT.npz'),seconds=time.monotonic()-start))
 print('HOT DONE',[(v['label'],v['status'],v['steps']) for v in rows],flush=True)
if __name__=='__main__':main()
