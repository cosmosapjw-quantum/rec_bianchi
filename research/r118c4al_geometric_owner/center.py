"""Causal scalar continuum/virtual interface at prescribed actual gas and geometry.
Native real/outer states, HII and finite first-law thermal endpoints respond together.
Two controlled edge-ownership choices; not a physical 2p photon stock equivalence.
"""
from pathlib import Path
import numpy as np,sys,json,hashlib,time,math,importlib.util,inspect
from scipy.interpolate import CubicSpline,PchipInterpolator
from scipy.constants import h,k,c,e
from scipy.sparse import csc_matrix
from scipy.sparse.linalg import splu
from scipy.linalg import solve
from scipy.optimize import brentq,root as nonlinear_root
from numpy.polynomial.legendre import leggauss,legval
from dataclasses import replace
from copy import copy
from types import SimpleNamespace
D=Path(__file__).resolve().parent;R=D.parent;Y=R/'r118c4y_physical_owner';B=Path.home()/'worktrees/bass-r109-native-20261124/research';W=B/'r118c4ae_weak_recoil';P=B/'r118c4af_positive_source';NLP=B/'r118c4ag_nonlocal_closure'
sys.path.insert(0,str(D));from thermal import Moments
from capture_moments import stage_kinetic
sys.path.insert(0,str(Y));spec=importlib.util.spec_from_file_location('owner',Y/'absolute_updated.py');m0=importlib.util.module_from_spec(spec);spec.loader.exec_module(m0)
ss=inspect.getsource(m0.affine).replace('return float(gas[0]),o,float(res)','return float(gas[0]),o,float(res),r,v,gamma')
ns=dict(vars(m0));exec(compile(ss,'affine_capture','exec'),ns);capture=ns['affine']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(a,b):return float(np.linalg.norm(a-b)/max(np.linalg.norm(b),1e-300))
I=np.arange(136,144);ii=np.r_[I+2,1];oo=np.setdiff1d(np.arange(313),ii);vi=np.r_[np.arange(40),np.arange(41,81)];iv=vi[I-100];FS=1e-14
def geo_mask(Q,E,nu0,d,lo,hi):
 inside=((E*e/h-nu0)/d>=lo)&((E*e/h-nu0)/d<=hi)
 q=Q.copy();np.fill_diagonal(q,0.);q[np.ix_(inside,inside)]=0.;np.fill_diagonal(q,-q.sum(0))
 assert min(q[~np.eye(len(q),dtype=bool)])>=0
 return q,inside
def owner_diag(Q,E,inside,v,Hs,T):
 ld=np.longdouble;A=Q.astype(ld);np.fill_diagonal(A,0);p=v.astype(ld);E0=E.astype(ld)-ld(E[40])
 rates=A*p[None,:]/ld(Hs);i,j=np.triu_indices(len(E),1);F=rates[i,j]-rates[j,i];en=(E0[i]-E0[j])*F
 cross=inside[i]^inside[j];outer=np.where(inside[i],j,i);groups=[inside[i]&inside[j],cross&(E0[outer]<0),cross&(E0[outer]>0),~inside[i]&~inside[j]]
 assert np.all(np.sum(groups,axis=0)==1)
 active=(A[i,j]>0)|(A[j,i]>0);net=(inside[i].astype(ld)-inside[j].astype(ld))*F
 pi=np.exp(-E0/(ld(T)*ld(m0.nd.K_B_EV_K)));pi[40]*=3;db=A*pi[None,:];lte=db[i,j]-db[j,i]
 out=[]
 for z in groups:
  z=z&active;g=max(float(abs(db[i[z],j[z]]).sum()+abs(db[j[z],i[z]]).sum()),1e-300)
  out.append([int(z.sum()),float(en[z].sum()),float(abs(en[z]).sum()),float(net[z].sum()),float(abs(F[z]).sum()),float(abs(lte[z]).sum())/g])
 cur=rates.sum(1,dtype=ld)-rates.sum(0,dtype=ld);node=(E0*cur).sum(dtype=ld);assert abs(node-en.sum(dtype=ld))<1e-9*max(float(abs(en).sum()),1e-300)
 assert abs(net.sum(dtype=ld)-cur[inside].sum(dtype=ld))<1e-9*max(float(abs(F).sum()),1e-300)
 return np.array(out,float)
def mask(Q,mode):
 q=Q.copy();np.fill_diagonal(q,0.)
 if mode=='cut':q[iv,:]=0.;q[:,iv]=0.
 elif mode=='retain':q[np.ix_(iv,iv)]=0.
 elif mode in ['centre','outer']:
  q[np.ix_(iv,iv)]=0.
  for i in iv:
   for j in np.setdiff1d(np.arange(81),iv):
    if (j==40)!=(mode=='centre'):q[i,j]=q[j,i]=0.
 elif mode!='restore':raise ValueError(mode)
 np.fill_diagonal(q,-q.sum(0));assert np.all(q-np.diag(q.diagonal())>=0)
 return q
def affine_block(s,off,a,w,J,ms):
 w=w/w.sum();x1=1-s.xHII;pi0,_=m0.fs._original_escape_factors(s.Dtau);gamma=pi0*s.Tvv[0];pi,tr=m0.fs.accurate_escape_factors(s.Dtau[None,:]/a[:,None]);inv=np.divide(pi,gamma[None,:],out=np.broadcast_to(1/(a[:,None]*s.Tvv[0]),pi.shape).copy(),where=gamma[None,:]>0);vv=1/(w@inv)
 Lya=m0.fs.LYA_FACT_CM3*s.H_s_inv/(s.nH_cgs*x1);ly=np.einsum('i,i,kij->kj',w,a,J[:,:,311:]);br=ms[:,None]*s.sr[None,:]+3*Lya*x1*ly[:,::-1]*np.array([1.664786871919931,1.])
 bv=vv[None,:]*x1*np.einsum('i,ij,kij->kj',w,1-pi,J[:,:,:311]);rhs=np.c_[br,bv].T
 A=np.block([[s.Trr,s.Trv],[s.Tvr.T,np.diag(vv)+off]])
 A[1,1]-=Lya;rhs[1]=ms*s.sr[1];ld=np.longdouble;center_row=A[1].astype(ld)
 Aoo=A[np.ix_(oo,oo)];Aoi=A[np.ix_(oo,ii)];sc=np.max(abs(Aoo),axis=1);assert min(sc)>0
 weights=np.r_[np.ones(8),3.];lu=splu(csc_matrix(Aoo/sc[:,None]));b=lu.solve(np.c_[rhs[oo],-Aoi*(x1*FS*weights)[None,:]]/sc[:,None])
 Z0=np.zeros((313,3));Z0[oo]=b[:,:3];Z1=np.zeros((313,9));Z1[oo]=b[:,3:];Z1[ii]=np.diag(x1*FS*weights)
 def phys(z):
  rr=z[:2];v=z[2:];return -s.Tvr.T@rr-off@v-gamma[:,None]*v
 F0=np.r_[phys(Z0)[I,0],float(ld(rhs[1,0])-center_row@Z0[:,0].astype(ld))]/s.H_s_inv;F1=np.vstack([phys(Z1)[I],np.asarray(-center_row@Z1.astype(ld),float)])*ms[0]/s.H_s_inv
 def end(f):
  z=Z0+Z1@f[:,None]*ms[None,:];r=z[:2];v=z[2:]
  err=float(np.max(abs((A@z-rhs)[oo]))/max(np.max(abs(rhs)),np.max(abs(A@z)),1e-300))
  eq=np.divide(-(s.Tvr.T@r+off@v),x1*gamma[:,None],out=np.zeros_like(v),where=gamma[:,None]>0)
  out=J[:,:,:311]+(eq.T[:,None,:]-J[:,:,:311])*tr[None,:,:];out[:,:,s.Dtau<=1e-30]=J[:,:,:311][:,:,s.Dtau<=1e-30]
  # The continuum interior outgoing closure: scalar local departure represented
  # by the same weak temporal moments. Outside retains native escape.
  out[:,:,I]=ms[:,None,None]*f[None,None,:8]*FS
  lyo=np.stack([r[1]/(3*x1),r[0]/x1*np.exp(-m0.fs.E32_EV/s.Tr_eV),r[0]/x1*np.exp(-m0.fs.E42_EV/s.Tr_eV)],axis=1)
  o=np.concatenate([out,np.broadcast_to(lyo[:,None,:],(3,len(a),3))],axis=2)
  source=np.sum(s.nH_cgs*(s.saha_ratio*x1*s.DAlpha_cgs+s.Alpha_cgs*(s.xe*s.xHII-s.saha_ratio*x1)));gas=(s.Beta_s_inv@r-ms*source)/s.H_s_inv
  src=np.r_[phys(z)[I,0],float(ld(rhs[1,0])-center_row@z[:,0].astype(ld))]/s.H_s_inv
  cgap=float(abs(r[1,0]-3*x1*FS*f[8]*ms[0])/max(abs(r[1,0]),abs(3*x1*FS*f[8]*ms[0]),1e-300))
  # Independently form the retained real 2p row directly from original snapshot minus native Ly-alpha escape/incoming.
  terms=np.r_[ld(ms[0])*ld(s.sr[1]),-s.Trr[1].astype(ld)*r[:,0].astype(ld),-s.Trv[1].astype(ld)*v[:,0].astype(ld),ld(Lya)*ld(r[1,0])]
  csource=float(terms.sum(dtype=ld)/ld(s.H_s_inv));gross=float(np.sum(abs(terms),dtype=ld)/ld(s.H_s_inv))
  cerror=abs(csource-src[8])/max(gross,1e-300);neterr=abs(csource-src[8])/max(abs(csource),abs(src[8]),1e-300)
  assert cgap<1e-12 and cerror<5e-15,('center_constraint_or_gross',cgap,cerror,neterr)
  return o,float(gas[0]),err,src,r[:,0],v[:,0],cgap,cerror,neterr
 return F0,F1,end,Z0,Z1,A,rhs
def hats(x,q):
 j=np.minimum(len(x)-2,np.searchsorted(x,q,side='right')-1);assert j.min()>=0 and q.max()<=x[-1]
 f=(q-x[j])/(x[j+1]-x[j]);P=np.zeros((len(x),len(q)));P[j,np.arange(len(q))]=1-f;P[j+1,np.arange(len(q))]=f
 assert P.min()>=0 and max(abs(x@P-q))<1e-12
 return P
def run(mode,n,N,kind,thermal="fixed",substeps=1):
 assert thermal=='fixed' and mode=='center_match_geo' and kind in ['event','event_joint']
 assert thermal in ["fixed","thermal_zero","thermal_recoil","kinetic_zero","kinetic_recoil","firstlaw_probe","capture_recoil","capture_probe"] and substeps in [1,2,4]
 original_N=N;liveT=thermal!="fixed";vig=Moments() if liveT else None;KT=1.5*k*3000/e
 t0=time.monotonic();ctx=m0.context(128);ref=Y/'physical_updated.npz';zz=np.load(ref);he=zz['u'];gas=zz['y'];assert N<=len(he)-1
 original_he=he.copy();original_gas=gas.copy()
 if substeps>1:
  he=np.r_[np.concatenate([np.linspace(l,r,substeps,endpoint=False) for l,r in zip(he[:-1],he[1:])]),he[-1]];gas=PchipInterpolator(original_he,gas,axis=0)(he);N*=substeps
 ctx.v=np.stack([np.interp(he,ctx.he,ctx.v[:,j]) for j in range(ctx.v.shape[1])],axis=1);ctx.he=he
 geo=Y/'PHYSICAL2.npz';g=np.load(geo);assert np.array_equal(g['u'],original_he) and sha(geo)==json.loads((Y/'physical_updated.json').read_text())['physical_sha']
 sh=CubicSpline(original_he,g['base_S'],axis=0);hh=CubicSpline(original_he,np.log(g['base_h']));c1=copy(ctx);c1.clock=SimpleNamespace(S=lambda u:-.5*ctx.clock.S(u) if u<he[0] else sh(u))
 m=m0.Map(c1,1.);G=m0.Graph(ctx);A=np.zeros((N,ctx.nr,314,7));gl,gw=leggauss(5);H=lambda u:np.exp(hh(u))*2.1842852410855023e-18
 nu=np.load(R/'r118c4ab_owner_decomposition/OWNERS.npz')['nu'];E=ctx.tab.energy_eV;nu_c=m0.nd.E21_EV*e/h;freq=np.r_[nu[I],nu_c]
 binding=json.loads((B/'r118c4aa_calibrated_source/SOURCE_BINDING.json').read_text());st=sorted(binding['states'][1:],key=lambda r:r['T']);zs=[np.load(W/v['name']/'WEAK.npz') for v in st];Ts=np.array([v['T'] for v in st])
 if kind=='event_joint':zs=[np.load(B/'r118c4ak_angular_goal/joint'/v['name']/'EVENT.npz') for v in st]
 x=zs[0][f'x{n}'];nu0=float(zs[0]['nu0']);coef=float(zs[0]['dnu'])/np.sqrt(Ts[0]);X=PchipInterpolator(he,gas[:,0]);Tm=PchipInterpolator(he,gas[:,1]*3000);dTm=Tm.derivative();v0=next(v for v in st if v['index']==0);nh0=v0['nHI']/(1-v0['x'])*np.exp(3*he[0]);Tr0=v0['Tr']*np.exp(he[0]);scale=8*np.pi*nu0**2*coef*np.sqrt(Tm(he[0]))/c**3/(nh0*np.exp(-3*he[0]))*1e-17
 if thermal.startswith('capture_'):
  hot=B/'r118c4ai_resolution/hot_guard/EVENT.npz';qhot=np.load(hot);st.append(dict(name='hot_guard',T=float(qhot['temperature'])));zs.append(qhot);Ts=np.r_[Ts,float(qhot['temperature'])]
 q0=np.load(P/'POSITIVE.npz');q1=np.load(NLP/'EVENT_GRAPH.npz') if kind=='event' else np.load(B/'r118c4ak_angular_goal/joint/LIFTED.npz') if kind=='event_joint' else np.load(NLP/'NONLOCAL.npz') if kind=='nonlocal' else None;K=[];Es=[]
 for state,z in zip(st,zs):
  den=float(z['z0'])*8*np.pi*nu0**2*float(z['dnu'])/c**3*float(z['neutral']);S=z[f'S{n}'] if kind=='weak' or state['name']=='hot_guard' else q0[f"{state['name']}_{n}_L"] if kind=='chain' else q1[f"{state['name']}_{n}_L" if kind in ('event','event_joint') else f"{state['name']}_{n}_selected"]
  a=-S/den;np.fill_diagonal(a,0.);K.append(a);Es.append(z[f'E{n}']/den)
 faces=np.r_[x[0],(x[:-1]+x[1:])/2,x[-1]];q,w=leggauss(12);v=(faces[:-1]+faces[1:])[:,None]/2+np.diff(faces)[:,None]*q/2;wt=np.diff(faces)[:,None]*w/2
 def fields(t,xlive=None,Tlive=None,dTlive=None):
  T=float(Tm(t)) if Tlive is None else float(Tlive);d=coef*np.sqrt(T);nh=nh0*np.exp(-3*t);tr=Tr0*np.exp(-t);phase=8*np.pi*nu0**2*d/c**3/nh/scale;Hf=H(t);j=min(len(Ts)-2,max(0,int(np.searchsorted(Ts,T)-1)));f=(T-Ts[j])/(Ts[j+1]-Ts[j]);assert -1e-12<=f<=1+1e-12
  C=((1-f)*K[j]+f*K[j+1])*(nh*(1-(X(t) if xlive is None else xlive))/Hf);Erow=((1-f)*Es[j]+f*Es[j+1])*(nh*(1-(X(t) if xlive is None else xlive))/Hf);me=wt*(1+d*v/nu0)**2;zr=np.exp(-h*d*v/(k*T));gg=me.sum(1);pi=(me*zr).sum(1)
  f0=np.exp(-h*(nu0+d*v)/(k*tr));z=np.expm1(h*d*v/k*(1/T-1/tr));a0=phase*np.exp(-h*nu0/(k*tr));ar=(me*zr*(z+f0)/(1-f0)).sum(1)/pi;pref=a0*pi*(1+ar);speed=nu0/d+faces*(1+.5*(float(dTm(t)) if dTlive is None else float(dTlive))/T);rate=speed[:-1]*(1+d*faces[:-1]/nu0)**2/gg
  return C,Erow,pi,gg,pref,a0*ar,rate,d,phase,speed[-1]*(1+d*faces[-1]/nu0)**2*phase
 def blue(u,d,i):
  face=nu0+21.25*d;j=np.searchsorted(nu,face);delay=np.log(nu[j]/face);tt=np.array([g(f(u)-delay) for f,g in zip(m.f,m.g)]);assert np.all(tt<he[i-1]) and np.isfinite(tt).all()
  _,w=m.state(u);before=tt<he[0];k0=np.clip(np.searchsorted(he,tt,side='right')-1,0,N-1);q0=2*(tt-he[k0])/(he[k0+1]-he[k0])-1
  dep=np.array([legval(q0[k],A[k0[k],k,j]) if not before[k] else 0. for k in range(ctx.nr)])
  zr=h*face/(k*ctx.model.tcmb0_K*np.exp(-u));plan=m0.p._planck_difference(np.full(ctx.nr,zr),tt-(u-delay));assert np.all(dep+plan+1/np.expm1(zr)>0)
  return float(w@(dep+plan))
 y=np.zeros(len(x));ys=[y.copy()];xx=float(gas[0,0]);tt=float(gas[0,1]);xs=[xx];thetas=[tt];thled=[];interfaces=[];kinrows=[];centerrows=[];ownerrows=[];led=[];limits=[];source=[];minpos=1e100;matrix=0.;restore=0.;minstock=1e100;root=0.;status='COMPLETE'
 for i in range(1,N+1):
  l,r=he[i-1:i+1];mid=(l+r)/2;dt=r-l;U=m.mom3(i,l,r,A)
  for t,ww in zip(gl,gw):
   f=(t+1)/2;u=l+dt*f;R0=m.t(u)-(u-ctx.lr);bb=m0.p._planck_difference(ctx.ef[None,:]/(m0.p.KB_NATIVE_EV_K*ctx.model.tcmb0_K*np.exp(-u)),R0)
   for k0 in range(5):U[k0]+=ww/2*bb*f**k0
  J=np.einsum('kjm,mrc->kjrc',m0.L,U);
  old=y.copy()
  def trial(xnext,tnext=None,audit=False):
   tnext=float(gas[i,1]) if tnext is None else float(tnext)
   assert 0<xnext<1 and tnext>0
   blocks=[];F0=np.zeros(9);F1=np.zeros((9,9))
   for j,u in enumerate([l,mid,r]):
    f=j/2;yy=(1-f)*gas[i-1]+f*gas[i];yy[0]=(1-f)*xx+f*xnext
    if liveT:yy[1]=(1-f)*tt+f*tnext
    Q,_=G.graph(yy[1]*3000,'wide');a,w=m.state(u)
    def build(q):
     return m0.populate(replace(ctx.model,H=H(u)),z=np.expm1(-u),xHII=yy[0],xe=yy[0],Tm_K=yy[1]*3000,incoming_virtual=ctx.zero[:311],incoming_lyman=ctx.zero[311:],Q=q)
    E_native=np.insert(E[100:180],40,m0.nd.E21_EV);q,inside=geo_mask(Q,E_native,nu0,coef*np.sqrt(yy[1]*3000),x[0],x[-1]);off,s=build(q);f0,f1,fin,*_=affine_block(s,off,a,w,J[:,j],m0.mass[:,j]);F0+=f0;F1+=f1;blocks.append((fin,s,m0.mass[0,j],Q,inside,yy[1]*3000,q))
   C,Erow,pi,gg,pref,ar,rate,d,phase,bluefac=fields(mid,(xx+xnext)/2,3000*(tt+tnext)/2 if liveT else None,3000*(tnext-tt)/dt if liveT else None);P0=hats(x,(freq-nu0)/d);V=P0.T/(phase*gg*FS)[None,:];bl=bluefac*blue(mid,d,i)
   L=C/pi[None,:];np.fill_diagonal(L,-L.sum(0));L[np.arange(len(x)-1),np.arange(1,len(x))]+=rate[1:];L[np.arange(len(x)),np.arange(len(x))]-=rate;Aatom=P0@F1@V/scale;L+=Aatom
   s0=(C*(ar[None,:]-ar[:,None])).sum(1)+P0@F0/scale;s0[-1]+=bl;M=np.eye(len(x))-dt*L;ix=int(np.argmax(pi));sumrow=np.ones(len(x))-dt*Aatom.sum(0);sumrow[0]+=dt*rate[0];M[ix]=sumrow
   rhs=old+dt*s0;rhs[ix]=math.fsum(old)+dt*(math.fsum(F0)/scale+bl);y=solve(M,rhs,check_finite=False)
   def act(y):
    f=V@y;F=F0+F1@f;ac=ar+y/pi;flux=C*(ac[None,:]-ac[:,None]);co=flux.sum(1);ad=-rate*y;ad[:-1]+=rate[1:]*y[1:];ad[-1]+=bl;at=P0@F/scale
    return f,F,flux,co,ad,at
   for _ in range(2):
    f,F,flux,co,ad,at=act(y);rr=old+dt*(co+ad+at)-y;rr[ix]=math.fsum(old-y)+dt*(math.fsum(at)+bl-rate[0]*y[0]);y+=solve(M,rr,check_finite=False)
   f,F,flux,co,ad,at=act(y);full=fields(r,xnext,3000*tnext if liveT else None,3000*(tnext-tt)/dt if liveT else None)[4]+y
   if min(full)<=0 or not np.isfinite(full).all():raise ValueError(('NONPOSITIVE_STOCK',i,float(min(full))))
   O=0.;gf=0.;fs=0.;centre=0.;materr=0.;cg=0.;cegross=0.;cenet=0.;kin=0.;kin2=np.zeros(2);inter=np.zeros((2,6));owned=np.zeros((4,6));support=[];E_native=np.insert(E[100:180],40,m0.nd.E21_EV);assert E_native.shape==(81,)
   for fin,s,ms,Q,inside,Tstage,qgeo in blocks:
    o,gf0,err,fout,rv,vv,cgap,cerror,neterr=fin(f);O+=o;gf+=gf0;materr=max(materr,err);fs+=fout;centre+=rv[1];cg=max(cg,cgap);cegross=max(cegross,cerror);cenet=max(cenet,neterr)
    if thermal.startswith('capture_'):
     zkin,z2=stage_kinetic(ctx.model.table,s,ms,rv);kin+=zkin;kin2+=z2
    if not audit:continue
    # Accepted stage native coordinate moments; no physical stock equivalence.
    vv0=np.insert(vv[100:180],40,rv[1]);owned+=owner_diag(Q,E_native,inside,vv0,s.H_s_inv,Tstage);support.append([int(inside.sum()),int(np.count_nonzero(qgeo-mask(Q,'outer'))),float(Tstage)]);cut=mask(Q,'cut');retain=mask(Q,'retain');dif=retain-cut;np.fill_diagonal(dif,0)
    cen=np.zeros_like(dif);cen[40,:]=dif[40,:];cen[:,40]=dif[:,40];ext=dif-cen
    for k0,M0 in enumerate([cen,ext]):
     np.fill_diagonal(M0,-M0.sum(0));cur=M0@vv0/s.H_s_inv
     inter[k0,0]+=cur[iv].sum();inter[k0,1]+=cur.sum()-cur[iv].sum();inter[k0,2]+=np.sum(abs(cur));ld=np.longdouble;offld=M0.astype(ld);np.fill_diagonal(offld,0);vld=vv0.astype(ld);eld=E_native.astype(ld)-ld(E_native[40]);pair_rate=offld*vld[None,:]/ld(s.H_s_inv);curld=pair_rate.sum(1,dtype=ld)-pair_rate.sum(0,dtype=ld);ener=float((eld*curld).sum(dtype=ld));ii0,jj0=np.triu_indices(81,1);ef=(eld[ii0]-eld[jj0])*(pair_rate[ii0,jj0]-pair_rate[jj0,ii0]);edge=float(ef.sum(dtype=ld));gross=float(abs(ef).sum(dtype=ld));assert abs(ener-edge)<1e-9*max(gross,1e-300),('pair_energy',ener,edge,gross);inter[k0,3]+=ener;inter[k0,4]+=gross;inter[k0,5]+=abs(ener-edge)
   rr=rel(F,fs);assert rr<1e-6 and materr<1e-8
   th=np.zeros(8)
   if liveT:
    xm=(xx+xnext)/2;Cg=1+ctx.model.f_he+xm
    Trl=Tr0*np.exp(-l)/3000;Trr=Tr0*np.exp(-r)/3000;Trm=Tr0*np.exp(-mid)
    Bc=m0.p.COMPTON_GAMMA_PER_T4_S_INV_K4*Trm**4/H(mid)*xm/Cg
    pred0,it0=vig.step(tt,Bc,dt,Trl,Trr);vm=vig.get(2+Bc,dt,0);wm=vig.get(2+Bc,dt,1)
    Eg=dt*.5*np.sum((x[:,None]-x[None,:])*flux)*h*d/e*scale;used=Eg if thermal.endswith('recoil') or thermal in ['firstlaw_probe','capture_probe'] else 0.
    part=KT*.5*(tt+tnext)*(xnext-xx);owned_part=part if thermal.startswith('kinetic_') else dt*kin if thermal.startswith('capture_') else 0.;force=-(used+part-owned_part)/(KT*Cg*dt)
    pred=float(pred0[0])+force*vm;integ=float(it0[0])+force*wm
    du=KT*((1+ctx.model.f_he+xnext)*tnext-(1+ctx.model.f_he+xx)*tt)
    comp=KT*Cg*Bc*(dt*(Trl+Trr)/2-integ);adi=2*KT*Cg*integ
    th=np.array([tnext-pred,Eg,used,du,comp,adi,part,du-comp+adi+used-owned_part])
   dep=P0@F
   nc=abs(math.fsum(dep)-math.fsum(F))/max(math.fsum(abs(F)),1e-300)
   en=abs(math.fsum((nu0+d*x)*dep)-math.fsum(freq*F))/(nu0*max(math.fsum(abs(F)),1e-300))
   assert max(nc,en)<1e-12
   cr=np.array([F[8],f[8]*FS,centre,cg,nc,en,(nu_c-nu0)/d,dt*F[8]*h*nu_c/e,cegross,cenet])
   return xnext-xx-dt*gf,(y,full,O,gf,fs,centre,materr,rr,C,Erow,pi,gg,ar,rate,d,bl,ix,at,ad,flux,F,f,th,inter,kin2*dt,cr,owned,np.array(support))
  width=max(.001,8*abs(gas[i,0]-gas[i-1,0]));lo=max(1e-8,xx-width);hi=min(1-1e-8,xx+width)
  try:
   if thermal in ['firstlaw_probe','capture_probe']:
    upper=min(Tr0*np.exp(-r)/3000,(2*Tr0*np.exp(-mid)/3000-tt),max(Ts)/3000)*(1-1e-12)
    samples=[]
    for temp in [max(min(Ts)/3000,upper-2/3000),upper-.25/3000,upper-.025/3000,upper-.0025/3000,upper]:
     try:
      xp=brentq(lambda q:trial(q,temp)[0],lo,hi,xtol=5e-15,rtol=1e-14);rx,dd=trial(xp,temp);rt=float(dd[-3][0]);Cg=1+ctx.model.f_he+(xx+xp)/2;Bc=m0.p.COMPTON_GAMMA_PER_T4_S_INV_K4*(Tr0*np.exp(-mid))**4/H(mid)*(xx+xp)/2/Cg;vm=vig.get(2+Bc,dt,0);need=rt*KT*Cg*dt/vm
      samples.append(dict(T_K=float(temp*3000),x=xp,Rx=rx,Rtheta=rt,kinetic_energy_needed_eV_H=float(need),photon_energy_eV_H=float(dd[-3][1]),modeled_particle_exchange_eV_H=float(dd[-3][6]),effective_kinetic_eV_H=float(dd[-1].sum())))
     except Exception as exc:samples.append(dict(T_K=float(temp*3000),refusal=str(exc)))
    (D/(thermal.upper()+'_BOUNDARY.json')).write_text(json.dumps(dict(step=i,initial_T_K=tt*3000,upper_T_K=upper*3000,native_upper_T_K=Tr0*np.exp(-r),spectral_upper_T_K=float(max(Ts)),dt=dt,samples=samples,scope='fixed-temperature atomic/photon roots and finite thermal residual scan; no root-exclusion theorem'),indent=2)+chr(10));print('FIRSTLAW_BOUNDARY',samples,flush=True);status='BOUNDARY_PROBED';break
   if liveT:
    def residual(v):
     q,d0=trial(float(v[0]),float(v[1]));return np.array([q,d0[-3][0]])
    guess=np.array([xx+gas[i,0]-gas[i-1,0],tt+gas[i,1]-gas[i-1,1]])
    rr0=nonlinear_root(residual,guess,method='hybr',options={'xtol':1e-9})
    z,tsol=map(float,rr0.x);res,data=trial(z,tsol)
    if max(abs(res),abs(data[-3][0]))>5e-12:raise ValueError(('JOINT_ROOT',i,rr0.message,res,float(data[-3][0])))
   else:
    z=brentq(lambda x:trial(x)[0],lo,hi,xtol=5e-15,rtol=1e-14);res,data=trial(z,audit=True);tsol=float(gas[i,1])
  except (ValueError,FloatingPointError,AssertionError) as ex:
   import traceback;traceback.print_exc();status='ROOT_OR_DOMAIN_REFUSED';print(status,i,repr(ex),flush=True);break
  y,full,O,gf,fs,centre,materr,rr,C,Erow,pi,gg,ar,rate,d,bl,ix,at,ad,flux,F,f,th,inter,kin2,cr,owned,support=data
  matrix=max(matrix,materr);root=max(root,abs(res));fr=1/np.expm1(E/(m0.p.KB_NATIVE_EV_K*ctx.model.tcmb0_K*np.exp(-r)))
  try:cof,ls,mi=m0.reconstruct(O,fr)
  except ValueError as ex:status='RETARDED_LIMITER_REFUSED';print(status,i,str(ex),flush=True);break
  xx=z;tt=tsol;xs.append(xx);thetas.append(tt);thled.append(th);interfaces.append(inter);kinrows.append(kin2);centerrows.append(cr);ownerrows.append((owned,support))
  A[i-1]=cof;limits.extend([i,*q] for q in ls);minpos=min(minpos,mi);minstock=min(minstock,float(min(full)))
  ec=dt*.5*np.sum((x[:,None]-x[None,:])*flux);direct=-dt*math.fsum(Erow*((ar+y/pi)-(ar+y/pi)[ix]));dn=math.fsum(y-old);na=dt*math.fsum(at);nb=dt*(bl-rate[0]*y[0]);nr=abs(dn-na-nb)/max(abs(na)+abs(nb)+np.sum(abs(y-old)),1e-300)
  ea=dt*math.fsum(x*at);ed=dt*math.fsum(x*ad);er=abs(math.fsum(x*(y-old))-ea-ed-ec)/max(abs(ea)+abs(ed)+abs(ec),1e-300)
  assert max(nr,er)<1e-5,(i,nr,er)
  led.append([ec*h*d/e,direct*h*d/e,na,nb,nr,er,gf,centre,bl,rr]);source.append(np.r_[F,f*FS]);ys.append(y.copy())
  if i%128==0:
   print(mode,n,kind,thermal,substeps,i,'root_defect',root,'matrix',matrix,'recoil',np.sum(np.array(led)[:,0])*scale,'T',tt*3000,flush=True)

 L=np.asarray(led).reshape(-1,10);Z=np.array(ys);name=f'{mode}_{kind}_{n}_{original_N}_{thermal}_s{substeps}';res=dict(mode=mode,n=n,requested=N,kind=kind,status=status,steps=len(L),root_defect=float(root),matrix_residual=matrix,min_positive=float(minpos),min_scaled_stock=float(minstock),limiter_count=len(limits),seconds=time.monotonic()-t0,history_sha=sha(ref),geometry_sha=sha(geo),owner_sha=sha(Y/'absolute_updated.py'),scale_photons_H=scale,scope='conditional quasi-steady 2p departure matching to continuum at actual native Lyalpha frequency; removes native Lyalpha Sobolev escape+incident pair; prescribed T and geometry; scalar Wien reference, no autonomous or polarized claim')
 if len(L):res.update(recoil_eV_H=float(L[:,0].sum()*scale),direct_recoil_eV_H=float(L[:,1].sum()*scale),net_atom_photons_H=float(L[:,2].sum()*scale),net_boundary_photons_H=float(L[:,3].sum()*scale),terminal_departure_photons_H=float(Z[-1].sum()*scale),number_ledger=float(max(L[:,4])),energy_ledger=float(max(L[:,5])),gas_change_from_owner=float(np.diff(he[:len(L)+1])@L[:,6]),energy_row_gross=float(np.sum(abs(L[:,0]-L[:,1]))/max(np.sum(abs(L[:,1])),1e-300)))
 res.update(final_x=xx,donor_final_x=float(gas[len(L),0]),delta_x=float(xx-gas[len(L),0]),thermal_mode=thermal,kinetic_energy_provider='effective successful capture and reciprocal inverse; fixed Tr radiative probabilities; no return-to-continuum loop' if thermal.startswith('capture_') else 'K_T theta_mid Delta x' if thermal.startswith('kinetic_') else 'none',substeps=substeps,original_requested=original_N,final_T_K=tt*3000,donor_final_T_K=float(gas[len(L),1])*3000,code_sha=sha(Path(__file__)),event_graph_sha=sha(NLP/'EVENT_GRAPH.npz' if kind=='event' else B/'r118c4ak_angular_goal/joint/LIFTED.npz'),thermal_code_sha=sha(D/'thermal.py'),abi_sha=json.loads((D/'SOURCE_ID.json').read_text())['abi_sha'])
 if len(centerrows):
  crr=np.array(centerrows);res.update(center_photon_number=float(np.diff(he[:len(L)+1])@crr[:,0]),center_photon_energy_eV_H=float(crr[:,7].sum()),center_mode_offset_min=float(crr[:,6].min()),center_mode_offset_max=float(crr[:,6].max()),center_match_max=float(crr[:,3].max()),hat_number_max=float(crr[:,4].max()),hat_energy_max=float(crr[:,5].max()),center_source_gross_max=float(crr[:,8].max()),center_source_net_max=float(crr[:,9].max()))
 if liveT and len(thled):
  tharr=np.array(thled);gross=np.sum(abs(tharr[:,3:6]),axis=1)+abs(tharr[:,2]);ab=abs(tharr[:,7]);assert np.all((ab<5e-14)|(ab/np.maximum(gross,1e-300)<1e-8))
  res.update(thermal_root=float(max(abs(tharr[:,0]))),gas_energy_absolute=float(max(ab)),gas_energy_gross=float(max(ab/np.maximum(gross,1e-300))),gas_energy_cumulative=float(sum(tharr[:,7])),photon_gas_recoil_mismatch=float(sum(tharr[:,1]-tharr[:,2])),particle_capacity_energy=float(sum(tharr[:,6])),vig_calls=vig.calls,vig_refused=vig.refused,vig_relative_width=vig.width)
 assert thermal=='fixed'
 np.savez_compressed(D/(name+'.npz'),ownership=np.asarray([v[0] for v in ownerrows]),support=np.asarray([v[1] for v in ownerrows]),gas_x=np.array(xs),gas_T=3000*np.array(thetas),thermal=np.array(thled),interface=np.array(interfaces),center=np.array(centerrows),kinetic=np.array(kinrows),u=he[:len(Z)],x=x,dy=Z,ledger=L,source=np.asarray(source),last=A[len(L)-1] if len(L) else A[0],limits=np.array(limits));(D/(name+'.json')).write_text(json.dumps(res,indent=2,allow_nan=False)+'\n');print(res,flush=True)
if __name__=='__main__':run(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[6],sys.argv[4],int(sys.argv[5]))
