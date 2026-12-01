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
class ThermalProblem(Problem):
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

  Eg=float(dt*.5*np.sum((x[:,None]-x[None,:])*flux)*h*d/e*scale);KT=1.5*k*3000/e;part=KT*.5*(tp+tn)*(xn-xp);owned=part if mode=='capacity' else dt*kin if mode=='capture' else 0.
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

def main():
 start=time.monotonic();p=ThermalProblem();hist=p.hist;he=p.he;a=1472;b=1487;A=np.zeros((b,p.nr,314,7));prefix_max=0.;gas_max=0.;active=[]
 for i in range(1,a):
  U=p.moments(i,A);J=np.einsum('kjm,mrc->kjrc',p.m0.L,U);ff=hist['source'][i-1,9:]/p.FS;xp,xn=hist['gas_x'][i-1:i+1];Tp,Tn=hist['gas_T'][i-1:i+1];l,r=he[i-1:i+1];mid=(l+r)/2;O=np.zeros((3,p.nr,314));gf=0.;F=np.zeros(9)
  for j,u in enumerate([l,mid,r]):
   f=j/2;xx=(1-f)*xp+f*xn;T=((1-f)*(Tp/3000)+f*(Tn/3000))*3000
   _,_,end,_=p.owner(u,xx,T,J[:,j],p.m0.mass[:,j]);o,g,_,fo,*_=end(ff);O+=o;gf+=g;F+=fo
  prefix_max=max(prefix_max,rel(F,hist['source'][i-1,:9]));gas_max=max(gas_max,abs(xn-xp-(r-l)*gf));co,ls,mi=p.m0.reconstruct(O,p.fr(i));A[i-1]=co;active.extend([[i,int(v[0]),int(v[1])] for v in ls])
  if i%256==0:print('PREFIX',i,time.monotonic()-start,prefix_max,flush=True)
 assert prefix_max<1e-10 and gas_max<1e-14 and np.array_equal(np.array(active),hist['limits'][:,:3].astype(int))
 # Independently reconstruct the actual prescribed-temperature window and kinetic input.
 base=A.copy();checks=[];kin=[]
 for i in range(a,b+1):
  U=p.moments(i,base);J=np.einsum('kjm,mrc->kjrc',p.m0.L,U);xp,xn=hist['gas_x'][i-1:i+1];bl,_=p.blue(i,base,a-1)
  z=p.block(i,xp,xn,J,hist['dy'][i-1],bl);err=rel(z['y'],hist['dy'][i]);assert err<1e-12 and abs(z['res'])<1e-14
  co,ls,mi=p.reconstruct(i,z['O']);base[i-1]=co
  checks.append(dict(step=i,stock_relative=err,gas_residual=z['res']))
  if i in [a,(a+b)//2,b]:kin+=p.kinetic_audit(i,J,hist['source'][i-1,9:]/p.FS)
 put(D/'PREFIX.json',dict(prefix=a-1,prefix_source_max=prefix_max,prefix_gas_max=gas_max,active=active,fixed_window=checks,archive_sha=sha(p.archive)))
 put(D/'KINETIC.json',dict(scope='Actual native successful capture/reciprocal inverse moments at nine stages; temperature derivative FD and LTE algebra; not complete microscopic kinetic-energy provider.',rows=kin))
 print('PREFIX AND KINETIC DONE',time.monotonic()-start,flush=True)
 raw={};lanes=[]
 for mode in ['capacity','capture','no_owner']:
  ar=A.copy();yp=hist['dy'][a-1].copy();xp=float(hist['gas_x'][a-1]);tp=float(hist['gas_T'][a-1])/3000;ys=[yp.copy()];xs=[xp];ts=[tp];out=[];records=[];refusal=None
  for i in range(a,b+1):
   lo,hi=p.domain(i,tp);l,r=he[i-1:i+1];J=np.einsum('kjm,mrc->kjrc',p.m0.L,p.moments(i,ar));cache={};samples=[];n_calls=[0]
   def at(tn):
    tn=float(tn)
    if tn in cache:return cache[tn]
    assert lo-1e-13<=tn<=hi+1e-13
    def f(xn):
     n_calls[0]+=1
     return p.live_block(i,xp,xn,tp,tn,J,yp,ar,mode)
    root=brentq(lambda x:f(x)['res'],max(1e-8,xp-.002),min(1-1e-8,xp+.002),xtol=5e-15,rtol=1e-14)
    z=f(root);assert abs(z['res'])<1e-13
    record=dict(T_K=tn*3000,x=root,Rtheta=z['thermal']['Rtheta'],energy=z['thermal']['energy'],capture=z['kinetic'],blue=z['blue'])
    samples.append(record);cache[tn]=(root,z);return cache[tn]
   try:
    if not lo<hi:raise ValueError('empty native temperature domain')
    zlo=at(lo);zhi=at(hi);fl=zlo[1]['thermal']['Rtheta'];fh=zhi[1]['thermal']['Rtheta']
    if fl*fh>0:
     # Additional interior samples: a failed bracket is not a theorem of absence.
     for v in [.25,.5,.75]:at(lo+(hi-lo)*v)
     ordered=sorted(cache);pairs=[(u,v) for u,v in zip(ordered,ordered[1:]) if cache[u][1]['thermal']['Rtheta']*cache[v][1]['thermal']['Rtheta']<=0]
     if not pairs:raise ValueError('NO_BRACKET_IN_SAMPLED_NATIVE_DOMAIN')
     lo1,hi1=pairs[0]
    else:lo1,hi1=lo,hi
    tn=brentq(lambda q:at(q)[1]['thermal']['Rtheta'],lo1,hi1,xtol=5e-15,rtol=1e-14)
    xn,z=at(tn);co,ls,mi=p.reconstruct(i,z['O'])
    th=z['thermal'];assert abs(th['Rtheta'])<5e-12 and abs(th['identity_defect'])<1e-13 and z['minimum']>0
    assert abs(th['energy'])<5e-14 or abs(th['energy'])/max(abs(th['delta_thermal'])+abs(th['compton'])+abs(th['adiabatic'])+abs(th['recoil']),1e-300)<1e-8
   except (ValueError,AssertionError,FloatingPointError) as exc:
    refusal=dict(step=i,reason=repr(exc),domain_K=[lo*3000,hi*3000],samples=samples,block_calls=n_calls[0]);print('REFUSED',mode,refusal,flush=True);break
   ar[i-1]=co;yp=z['y'];xp=float(xn);tp=float(tn);ys.append(yp.copy());xs.append(xp);ts.append(tp);out.append(co)
   records.append(dict(step=i,x=xp,T_K=3000*tp,T_r_K=p.Tr0*np.exp(-r),domain_K=[lo*3000,hi*3000],thermal=th,kinetic=z['kinetic'],kinetic_channels=z['kinetic_channels'],gas_residual=z['res'],min_stock=z['minimum'],limiter_cells=len(ls),number_ledger=z['number_ledger'],energy_ledger=z['energy_ledger'],block_calls=n_calls[0],blue=z['blue']))
   print('ROOT',mode,i,xp,3000*tp,th['Rtheta'],th['energy'],flush=True)
  raw[mode+'_x']=np.array(xs);raw[mode+'_T']=3000*np.array(ts);raw[mode+'_dy']=np.array(ys);raw[mode+'_A']=np.array(out)
  lanes.append(dict(mode=mode,steps=len(records),status='COMPLETE' if len(records)==b-a+1 else 'REFUSED',rows=records,refusal=refusal))
  # Durable partial per-lane output before next path.
  put(D/f'{mode.upper()}_LANE.json',lanes[-1])
 np.savez_compressed(D/'THERMAL.npz',**raw)
 put(D/'THERMAL.json',dict(scope='Actual fixed external geometry thermal+gas+photon eliminated root on bounded late window; actual moving Doppler/face, source-dependent capture. Physical native table domain only. No artificial kinetic closure or full history convergence.',window=[a,b],prefix_sha=sha(D/'PREFIX.json'),kinetic_sha=sha(D/'KINETIC.json'),lanes=lanes,raw_sha=sha(D/'THERMAL.npz'),seconds=time.monotonic()-start))
 print('THERMAL DONE',[(v['mode'],v['status'],v['steps']) for v in lanes],flush=True)
if __name__=='__main__':main()
