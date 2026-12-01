"""Reconstruct accepted C4AL weak history at stored accepted gas and continuum f.
Only original weak affine emission/propagation and reconstruction are replayed; no nonlinear root substitution.
"""
from pathlib import Path
import numpy as np,sys,json,hashlib,time,math,importlib.util
from scipy.constants import h,k,c,e
from scipy.interpolate import CubicSpline
from dataclasses import replace
from copy import copy
from types import SimpleNamespace
from scipy.optimize import linprog,brentq
from numpy.polynomial.legendre import leggauss,legvander,legval,legder,legroots
from weak_math import C,M,moment_to_coeff,coeff_to_moment,event_map,weak_forward,weak_transpose
D=Path(__file__).resolve().parent;R=D.parent;P=R/'r118c4al_geometric_owner';Y=R/'r118c4y_physical_owner';V=R/'r118c4av_weighted_bath';AY=R/'r118c4ay_causal_transpose'
B=Path.home()/'worktrees/bass-r109-native-20261124/research'
sys.path.insert(0,str(AY));from history_response import Local
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def put(p,z):p.write_text(json.dumps(z,indent=2,allow_nan=False)+'\n')
def rel(a,b):return float(np.linalg.norm(a-b)/max(np.linalg.norm(a),np.linalg.norm(b),1e-300))
def lp(x):
    grid=np.linspace(-1,1,65)
    for it in range(8):
      V=legvander(grid,6);g=V[:,:3]@x;A=np.c_[-V[:,3:],V[:,3:]]
      r=linprog(np.ones(8),A_ub=A,b_ub=g-1e-10,bounds=(0,None),method='highs')
      if not r.success:return None
      h=r.x[:4]-r.x[4:];co=np.r_[x,h];roots=legroots(legder(co));roots=roots.real[(abs(roots.imag)<1e-10)&(abs(roots.real)<1)]
      zz=np.r_[-1,1,roots];vv=legval(zz,co)
      if vv.min()>0:return h,grid,A,r
      grid=np.unique(np.r_[grid,zz[vv<=0]])
    return None
def active_audit(O,fr,co,step,ray,ch,reconstruct):
    low=C@O[:,ray,ch];low[0]+=fr[ch];scale=max(np.max(abs(low)),fr[ch]);x=low/scale
    z=lp(x);assert z is not None
    h0,grid,A,res=z;assert np.max(abs(h0*scale-co[ray,ch,3:]))<1e-8*scale
    support=np.flatnonzero(res.x>1e-9);tight=np.flatnonzero(abs(res.ineqlin.residual)<1e-8)
    V=legvander(grid,6);AA=A[np.ix_(tight,support)]
    maxi=int(np.argmax(abs(low)));dom=abs(low[maxi])>fr[ch]
    tests=[]
    for d in np.eye(3):
      ds=float(np.sign(low[maxi])*d[maxi]) if dom else 0.
      dx=d-x*ds
      rhs=V[tight,:3]@dx
      dv=np.linalg.lstsq(AA,rhs,rcond=None)[0];v=np.zeros(8);v[support]=dv;pred=ds*h0+v[:4]-v[4:]
      for eps in [1e-5,1e-6,1e-7]:
        vals=[];keys=[]
        for sign in [-1,1]:
          oo=O[:,ray:ray+1].copy();oo[:,0,ch]+=sign*eps*scale*(M@d)
          try:cf,ls,mi=reconstruct(oo,fr)
          except ValueError:vals.append(None);keys.append(None);continue
          vals.append(cf[0,ch,3:]/scale)
          x1=low+sign*eps*scale*d;s1=max(np.max(abs(x1)),fr[ch]);p=lp(x1/s1)
          keys.append(None if p is None else (p[1].tolist(),np.flatnonzero(p[3].x>1e-9).tolist(),np.flatnonzero(abs(p[3].ineqlin.residual)<1e-8).tolist()))
        if any(a is None for a in vals):
          tests.append(dict(direction=d.tolist(),eps=eps,status='REFUSED'));continue
        a,b=vals;center=(b-a)/(2*eps);one=(b+a-2*h0)/eps
        same=all(q==(grid.tolist(),support.tolist(),tight.tolist()) for q in keys)
        tests.append(dict(direction=d.tolist(),eps=eps,status='OK',fixed_set=bool(same),central_relative=rel(center,pred),one_sided_gap=float(np.linalg.norm(one)),constraint_residual=float(np.linalg.norm(AA@dv-rhs)),central=center.tolist(),pred=pred.tolist()))
    return dict(step=step,ray=ray,channel=ch,scale=float(scale),support=support.tolist(),tight=tight.tolist(),rank=int(np.linalg.matrix_rank(AA)),grid_points=len(grid),tests=tests)
def main():
 start=time.monotonic();rng=np.random.default_rng(1729)
 srcfile=P/'center.py';spec=importlib.util.spec_from_file_location('original_center',srcfile);z0=importlib.util.module_from_spec(spec);spec.loader.exec_module(z0);m0=z0.m0
 archive=P/'center_match_geo_event_joint_16_1773_fixed_s1.npz';hist=np.load(archive);base=np.load(Y/'physical_updated.npz');geo=np.load(Y/'PHYSICAL2.npz');cap=np.load(V/'CAPTURE.npz');av=np.load(V/'REPLAY.npz')
 old=json.loads((AY/'HISTORY.json').read_text())
 for p,h0 in old['source_sha'].items():assert sha(R/p)==h0
 assert np.array_equal(hist['u'],base['u']) and np.array_equal(geo['u'],base['u']) and np.array_equal(cap['clock'][:,0],hist['u'][1409:1537])
 he=hist['u'];ctx=m0.context(128);ctx.v=np.stack([np.interp(he,ctx.he,ctx.v[:,j]) for j in range(ctx.v.shape[1])],axis=1);ctx.he=he
 sh=CubicSpline(he,geo['base_S'],axis=0);hh=CubicSpline(he,np.log(geo['base_h']));cc=copy(ctx);cc.clock=SimpleNamespace(S=lambda u:-.5*ctx.clock.S(u) if u<he[0] else sh(u))
 m=m0.Map(cc,1.);G=m0.Graph(ctx);H=lambda u:np.exp(hh(u))*2.1842852410855023e-18
 bind=json.loads((B/'r118c4aa_calibrated_source/SOURCE_BINDING.json').read_text());states=sorted(bind['states'][1:],key=lambda r:r['T']);ev=np.load(B/'r118c4ak_angular_goal/joint'/states[0]['name']/'EVENT.npz');nu0=float(ev['nu0']);coef=float(ev['dnu'])/np.sqrt(states[0]['T']);E_native=np.insert(ctx.tab.energy_eV[100:180],40,m0.nd.E21_EV)
 nr=ctx.nr;src=np.asarray(ctx.src,int);N=1536;i0=1472;K=N-i0+1;A=np.zeros((N,nr,314,7));gl,gw=leggauss(5);FS=z0.FS
 expected=hist['limits'];assert set(expected[:,0])=={918,919}
 locs=[];evmaps=[];raw={};act=[];keys=[];gaschecks=[];maxg=0.;maxsrc=0.;maxmom=0.;maxocc=0.;maxmompar=0.;minpositive=1e100
 def owner(u,x,T,J,ms,ff):
  Q,_=G.graph(T,'wide');q,_=z0.geo_mask(Q,E_native,nu0,coef*np.sqrt(T),hist['x'][0],hist['x'][-1])
  a,w=m.state(u);off,ss=m0.populate(replace(ctx.model,H=H(u)),z=np.expm1(-u),xHII=x,xe=x,Tm_K=T,incoming_virtual=ctx.zero[:311],incoming_lyman=ctx.zero[311:],Q=q)
  ff0,ff1,end,*_=z0.affine_block(ss,off,a,w,J,ms)
  return end(ff),(ss,off,a,w)
 for i in range(1,N+1):
  l,r=he[i-1:i+1];dt=r-l;mid=(l+r)/2;U=m.mom3(i,l,r,A)
  if i>=i0:
   evmap=event_map(m,he,i,i0-1);evmaps.append(evmap)
   # Native moment map on identical window-restricted actual reconstructed coefficients.
   restricted=np.zeros_like(A) if i==i0 else restricted
   if i>i0:restricted[i-2]=A[i-2]
   exact=m.mom3(i,l,r,restricted);cal=weak_forward(A[i0-1:],evmap,src,nr)
   maxmompar=max(maxmompar,rel(exact,cal))
   assert rel(exact,cal)<1e-11 or np.max(abs(exact-cal))<1e-27,(i,rel(exact,cal))
  for t,w in zip(gl,gw):
   f=(t+1)/2;u=l+dt*f;R0=m.t(u)-(u-ctx.lr);bb=m0.p._planck_difference(ctx.ef[None,:]/(m0.p.KB_NATIVE_EV_K*ctx.model.tcmb0_K*np.exp(-u)),R0)
   for k0 in range(5):U[k0]+=w/2*bb*f**k0
  J=np.einsum('kjm,mrc->kjrc',m0.L,U);ff=hist['source'][i-1,9:]/FS
  xp,xn=hist['gas_x'][i-1:i+1];Tp,Tn=hist['gas_T'][i-1:i+1];O=np.zeros((3,nr,314));gf=0.;fout=np.zeros(9);ls0=[]
  for j,u in enumerate([l,mid,r]):
   frac=j/2;xx=(1-frac)*xp+frac*xn;T=((1-frac)*(Tp/3000)+frac*(Tn/3000))*3000
   ans,fac=owner(u,xx,T,J[:,j],m0.mass[:,j],ff)
   O+=ans[0];gf+=ans[1];fout+=ans[3]
   if i>=i0:ls0.append(Local(z0,*fac))
  maxg=max(maxg,abs(xn-xp-dt*gf));maxsrc=max(maxsrc,rel(fout,hist['source'][i-1,:9]))
  fr=1/np.expm1(ctx.tab.energy_eV/(m0.p.KB_NATIVE_EV_K*ctx.model.tcmb0_K*np.exp(-r)))
  co,ls,mi=m0.reconstruct(O,fr);A[i-1]=co;minpositive=min(minpositive,mi);maxmom=max(maxmom,rel(coeff_to_moment(co),O))
  for z in ls:
   ray,ch=map(int,z[:2]);keys.append([i,ray,ch])
   act.append(active_audit(O,fr,co,i,ray,ch,m0.reconstruct))
   raw[f'active_{i}_{ray}_{ch}_O']=O[:,ray,ch];raw[f'active_{i}_{ray}_{ch}_co']=co[ray,ch];raw[f'active_{i}_{ray}_{ch}_fr']=np.array(fr[ch])
  if 1409<=i<=1536:
   occ=co[:,:311,:].sum(-1)+fr[None,:];maxocc=max(maxocc,rel(occ,cap['rays'][i-1409]))
  if i>=i0:locs.append(ls0)
  if i in [1472,1504,1536]:
   fdir=rng.normal(size=9);fdir*=max(np.linalg.norm(ff)/9,1.)
   def residual(xend,eta=0.,temp=Tn):
    z=0.
    for j,u in enumerate([l,mid,r]):
     frac=j/2;xx=(1-frac)*xp+frac*xend;T=((1-frac)*(Tp/3000)+frac*(temp/3000))*3000
     ans,_=owner(u,xx,T,J[:,j],m0.mass[:,j],ff+eta*fdir);z+=ans[1]
    return float(xend-xp-dt*z)
   dx=1e-6;re0=residual(xn);rx=(residual(xn+dx)-residual(xn-dx))/(2*dx)
   de=1e-3;reta=(residual(xn,de)-residual(xn,-de))/(2*de);rt=(residual(xn,0.,Tn+.01)-residual(xn,0.,Tn-.01))/.02
   pred=-reta/rx;derivs=[]
   for ep in [1e-2,1e-3]:
    rplus=brentq(lambda x:residual(x,ep),xn-.001,xn+.001,xtol=5e-15,rtol=1e-14)
    rminus=brentq(lambda x:residual(x,-ep),xn-.001,xn+.001,xtol=5e-15,rtol=1e-14)
    fd=(rplus-rminus)/(2*ep);derivs.append(dict(eps=ep,fd=fd,rel=abs(fd-pred)/max(abs(fd),abs(pred),1e-30)))
   gaschecks.append(dict(step=i,R0=re0,Rx=rx,Reta=reta,RT_per_K=rt,predicted_dx_deta=pred,conditional_dx_dT_K=-rt/rx,finite_differences=derivs))
  if i%128==0 or i in [918,919,1536]:print('REPLAY',i,'seconds',time.monotonic()-start,'gas',maxg,'source',maxsrc,'capture',maxocc,'limits',keys,flush=True)
 assert np.array_equal(np.array(keys),expected[:,:3].astype(int)),(keys,expected)
 last=rel(A[-1],av['last']);assert last<1e-7 and maxocc<1e-7 and maxg<1e-11 and maxsrc<1e-6 and maxmom<1e-12
 assert len(locs)==len(evmaps)==K and len(act)==6
 raw['late_A']=A[i0-1:];raw['steps']=np.arange(i0,N+1);raw['source_indices']=src
 ptr=[0];ints=[];weights=[]
 for em in evmaps:
  ii,rr,cc,ww,_=em;ptr.append(ptr[-1]+len(ii));ints.append(np.column_stack([ii,rr,cc]));weights.append(ww)
 raw['event_ptr']=np.array(ptr);raw['event_indices']=np.concatenate(ints);raw['event_weights']=np.concatenate(weights)
 # Complete actual fixed-gas weak-history perturbation map; late accepted limiter inactive.
 smooth=np.sin(np.linspace(.1,2.,K))[:,None]*rng.normal(size=(1,9));imp=np.zeros((K,9));imp[0,0]=1
 def forward(f,fb=True):
  DA=np.zeros((K,nr,314,7))
  for ii,loc in enumerate(locs):
   U=weak_forward(DA,evmaps[ii],src,nr) if fb else np.zeros((5,nr,313))
   J=np.einsum('kjm,mrc->kjrc',m0.L,U);O=np.zeros((3,nr,314))
   for k0 in range(3):
    for j in range(3):O[k0]+=loc[j].apply(m0.mass[k0,j]*f[ii],J[k0,j])
   DA[ii]=moment_to_coeff(O)
  return DA
 def adj(q):
  bar=q.copy();fbar=np.zeros((K,9))
  for ii in range(K-1,-1,-1):
   Obar=np.einsum('km,...k->m...',C,bar[ii,...,:3]);Jbar=np.zeros((3,3,nr,313))
   for k0 in range(3):
    for j in range(3):
     a,b=locs[ii][j].transpose(Obar[k0]);fbar[ii]+=m0.mass[k0,j]*a;Jbar[k0,j]=b
   Ubar=np.einsum('kjm,kjrc->mrc',m0.L,Jbar);weak_transpose(bar,evmaps[ii],src,Ubar)
  return fbar
 out=[]
 for name,f in [('smooth',smooth),('impulse',imp)]:
  v=forward(f);v0=forward(f,False);q=rng.normal(size=v.shape);b=adj(q);lhs=float(np.sum(v*q));rhs=float(np.sum(f*b));dot=abs(lhs-rhs)/max(abs(lhs),abs(rhs),1.);assert dot<1e-10
  # Independent original mom3 tangent replay on actual perturbation coefficients at selected late receivers.
  DA=np.zeros_like(A);DA[i0-1:]=v;diff=[]
  for i in [i0,1504,1536]:
   a=m.mom3(i,he[i-1],he[i],DA);b0=weak_forward(v,evmaps[i-i0],src,nr);diff.append(rel(a,b0))
  assert max(diff)<1e-11 or np.max(abs(v))<1e-300
  out.append(dict(direction=name,dot_relative=dot,feedback_relative=rel(v,v0),native_moment_relative=diff,coefficient_norm=float(np.linalg.norm(v)),post_initial_norm=float(np.linalg.norm(v[1:])),first_feedback_step=int(i0+np.flatnonzero(np.linalg.norm((v-v0).reshape(K,-1),axis=1)>0)[0]) if np.any(v-v0) else None))
  raw.update({name+'_f':f,name+'_out':v,name+'_without_feedback':v0,name+'_q':q,name+'_fbar':b})
 # Test local weak operator transpose independent of history chain, with random normalized trial direction.
 b=np.zeros_like(A[i0-1:]);z=rng.normal(size=(5,nr,313));vv=rng.normal(size=b.shape);em=evmaps[-1];q=weak_forward(vv,em,src,nr);weak_transpose(b,em,src,z);dot=abs(float(np.sum(q*z)-np.sum(vv*b)))/max(abs(float(np.sum(q*z))),abs(float(np.sum(vv*b))),1.)
 assert dot<1e-10
 np.savez_compressed(D/'WEAK.npz',**raw)
 put(D/'WEAK.json',dict(scope='accepted-history affine replay using archived gas and interior f, fixed geometry. Exact native event-split GL5 weak derivative and transpose on late inactive limiter window only. Active LP local directional tests and conditional fixed-f,J gas root. Not full coupled root or moving geometry derivative.',steps=N,window=[i0,N],active_keys=keys,active=act,max_gas_residual=maxg,max_source_relative=maxsrc,max_moment_relative=maxmom,max_capture_relative=maxocc,last_relative=last,min_positive=minpositive,native_event_moment_relative=maxmompar,weak_local_dot=dot,active_event_segments=int(ptr[-1]),event_splits=sum(x[-1] for x in evmaps),directions=out,gas_checks=gaschecks,source_sha=old['source_sha'],previous_capture_sha=sha(V/'CAPTURE.npz'),previous_replay_sha=sha(V/'REPLAY.npz'),raw_sha=sha(D/'WEAK.npz'),seconds=time.monotonic()-start))
 print('WEAK DONE',out,gaschecks,flush=True)
if __name__=='__main__':main()
