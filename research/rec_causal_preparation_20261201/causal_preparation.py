"""Bounded causal preparation using the actual C4BC split-domain owner.
Earlier gas from independent EMLA or live capacity/capture; no archived x/T
trajectory supplied to evolution. Map and H before splice are stated prescribed
geometry. New positive scattering graph compiled at 3031 K; no table extrapolation.
"""
import argparse,json,sys,math,time,hashlib
from pathlib import Path
import numpy as np
from scipy.optimize import root
from scipy.interpolate import PchipInterpolator
from scipy.constants import c,h,k,e
D=Path(__file__).resolve().parent; OLD=D.parent/'rec_independent_20261201'
sys.path.insert(0,str(OLD)); import classical,startup,admissible
from startup import HotProblem

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def put(p,j):Path(p).write_text(json.dumps(j,indent=2,allow_nan=False)+'\n')
def geometry_and_graph(p,he):
 old=p.he.copy();u0=float(old[0]);H0=p.H;ctx=p.ctx
 # Original BASS geometric input, already stored for earlier epochs. Match only
 # H at splice; it is a prescribed background, not a solved Einstein history.
 gp=PchipInterpolator(ctx.ge,np.log(ctx.g['h']),extrapolate=False)
 anchor=float(gp(u0));assert np.isfinite(anchor) and he[0]>=ctx.ge[0]
 p.H=lambda u: H0(u) if u>=u0 else float(H0(u0)*np.exp(gp(u)-anchor))
 # Keep old ray labels and characteristic map anchored at u0. Its support
 # includes the earlier interval plus maximum delay for span <= .002.
 assert he[0]>=u0-.0019
 p.he=he;p.ctx.he=he;p.m.c.he=he
 path=D/'graph_3031/EVENT.npz';q=np.load(path);T=float(q['temperature']);assert T>p.Ts[-1] and np.array_equal(p.x,q['x16']) and float(q['nu0'])==p.nu0
 den=float(q['z0'])*8*np.pi*p.nu0**2*float(q['dnu'])/c**3*float(q['neutral']);a=-q['S16']/den;np.fill_diagonal(a,0)
 assert np.array_equal(a,a.T) and np.all(a>=0) and np.isfinite(a).all()
 assert np.isclose(float(q['dnu'])/np.sqrt(T),p.coef,rtol=1e-14)
 p.Ts=np.r_[p.Ts,T];p.K.append(a);p.Es.append(q['E16']/den);p.graph_paths[str(path)]=sha(path)
 return dict(u0=u0,early_H=float(p.H(he[0])),splice_H=float(p.H(u0)),H_left_limit=float(p.H(np.nextafter(u0,-np.inf))),T_graph_range=p.Ts.tolist(),min_retarded_delay=float(np.min(ctx.lr)),max_retarded_delay=float(np.max(ctx.lr)))

def solve_step(p,i,xp,tp,yp,A,mode,xpred,tpred):
 # Use scaled local variables for Newton. Never accept an out-of-domain probe.
 l,r=p.he[i-1:i+1];dt=r-l;lo,hi=p.domain(i,tp);lo+=1e-13;hi-=1e-13
 J=np.einsum('kjm,mrc->kjrc',p.m0.L,p.moments(i,A))
 xs=max(abs(xpred-xp),dt,1e-7);ts=max((hi-lo)*1e-5,1e-7)
 guess=np.array([(xpred-xp)/xs,(max(lo,min(hi,tpred))-tp)/ts]);calls=0;invalid=[];memo={}
 def trial(v):
  nonlocal calls
  x=float(xp+v[0]*xs);t=float(tp+v[1]*ts)
  if not(0<x<1 and lo<=t<=hi):raise ValueError('outside admissible domain')
  key=(x,t)
  if key not in memo:
   calls+=1;memo[key]=p.live_block(i,xp,x,tp,t,J,yp,A,mode)
  z=memo[key];return np.array([z['res']/xs,z['thermal']['Rtheta']/ts]),z,x,t
 def accept(v):
  rr,z,x,t=trial(v);th=z['thermal'];assert abs(z['res'])<1e-13 and abs(th['Rtheta'])<5e-12 and abs(th['identity_defect'])<1e-13 and z['minimum']>0
  assert abs(th['energy'])<5e-14 or abs(th['energy'])/max(sum(abs(th[k]) for k in ['delta_thermal','compton','adiabatic','recoil']),1e-300)<1e-8
  co,ls,mi=p.reconstruct(i,z['O']);return dict(x=x,theta=t,z=z,co=co,limits=ls,calls=calls,domain=[lo*3000,hi*3000],method='scaled local root')
 try:
  sol=root(lambda v:trial(v)[0],guess,method='hybr',options={'xtol':1e-9,'maxfev':32})
  if sol.success or np.max(abs(trial(sol.x)[0]))<1e-7:return accept(sol.x),None
  invalid.append(str(sol.message))
 except (ValueError,AssertionError,FloatingPointError) as ex:invalid.append(repr(ex))
 # Original gas/thermal brackets with actual local predictor, then positive-only fallback.
 v,err=HotProblem.trial(p,i,xp,tp,yp,A,mode)
 if v is not None:v['method']='original bracket';return v,None
 v,err2=admissible.trial(p,i,xp,tp,yp,A,mode)
 if v is not None:v['method']='admissible bracket';return v,None
 return None,dict(step=i,scaled_root=invalid,original=err,admissible=err2)

def run(n,mode,span,post):
 t0=time.monotonic();p=HotProblem(None,True);u0=float(p.he[0]);u1=float(p.he[1]);he=np.r_[np.linspace(u0-span,u0,n+1),np.linspace(u0,u1,post+1)[1:]];geo=geometry_and_graph(p,he)
 src=classical.source();gas,meta=classical.run(src,'emla',method='Radau',tol=1e-11,u1=float(he[-1]),nq=2001)
 # Dense values only to predict the nonlinear root; exact independent endpoint
 # interpolation is NOT a reference trajectory constraint in live modes.
 xref=PchipInterpolator(gas['u'],gas['x'])(he);tref=PchipInterpolator(gas['u'],gas['tm'])(he)
 p.gas=np.c_[xref,tref/3000];p.hist={'gas_T':tref};A=np.zeros((len(he)-1,p.nr,314,7));xp=float(xref[0]);tp=float(tref[0]/3000);yp=np.zeros(len(p.x))
 # Pure Planck departure at earlier local start, not claimed true z=1600 radiation.
 # Prescribed EMLA mode deliberately permits gas residual, a separate comparison.
 target=OLD/'capture_1_prepared.npz';station=np.load(target);s0=station['dy'][0];base=np.load(OLD/'capture_1.npz')
 rows=[];xs=[xp];ts=[tp];ys=[yp.copy()];fail=None;pre=None
 tag=f'{mode}_{n}_s{span:g}_p{post}';out=D/tag;out.mkdir(exist_ok=False)
 for i in range(1,len(he)):
  stepmode='capture' if i>n else mode
  if stepmode=='prescribed':
   xn=float(xref[i]);tn=float(tref[i]/3000);J=np.einsum('kjm,mrc->kjrc',p.m0.L,p.moments(i,A))
   try:
    z=p.live_block(i,xp,xn,tp,tn,J,yp,A,'capture');co,ls,mi=p.reconstruct(i,z['O']);v=dict(x=xn,theta=tn,z=z,co=co,limits=ls,calls=1,method='prescribed independent EMLA')
   except (ValueError,AssertionError,FloatingPointError) as ex:fail=dict(step=i,reason=repr(ex));break
  else:
   v,fail=solve_step(p,i,xp,tp,yp,A,stepmode,float(xref[i]),float(tref[i]/3000))
   if v is None:break
   z=v['z'];xn=v['x'];tn=v['theta']
  A[i-1]=v['co'];yp=z['y'];xp=xn;tp=tn;xs.append(xp);ts.append(tp);ys.append(yp.copy())
  row=dict(i=i,u=float(he[i]),mode=stepmode,method=v['method'],x=xp,T_K=3000*tp,Tr_K=float(p.Tr0*np.exp(-he[i])),gas_residual=z['res'],thermal=z['thermal'],kinetic=z['kinetic'],min_stock=z['minimum'],number_ledger=z['number_ledger'],energy_ledger=z['energy_ledger'],calls=v['calls'],limits=len(v['limits']),departure_photons_per_H=float(math.fsum(yp)*p.scale))
  rows.append(row)
  if i==n:
   # Exact C3 reference stock comparison is diagnostic only: gas differs.
   ret=p.m.t(u0);cover=ret>=he[0];d=np.linalg.norm(yp-s0)/max(np.linalg.norm(s0),1e-300)
   pre=dict(u=u0,x=xp,T_K=3000*tp,original_x=float(base['x'][0]),original_T_K=float(base['T_K'][0]),emla_x=float(xref[n]),emla_T_K=float(tref[n]),stationary_relative_l2=float(d),stock_relative_sum=float(math.fsum(yp)/math.fsum(s0)),retarded_channels_covered=int(np.sum(np.all(cover,axis=0))),retarded_ray_channel_fraction=float(cover.mean()),blue_delay_covered=bool(u0-span<=u0-5.7e-5),max_departure_occupation=float(np.max(abs(A[:i]))))
   print(tag,'PREPARATION',pre,flush=True)
  if i==1 or i%4==0 or i>n:print(tag,i,stepmode,v['method'],xp,3000*tp,row['departure_photons_per_H'],flush=True)
  if i%8==0 or i>=n:
   np.savez_compressed(out/'checkpoint.npz',u=he[:i+1],x=xs,T_K=3000*np.array(ts),dy=ys,history=A[:i]);put(out/'checkpoint.json',dict(rows=rows,pre=pre))
 raw=out/'RESULT.npz';np.savez_compressed(raw,u=he[:len(rows)+1],x=np.array(xs),T_K=3000*np.array(ts),dy=np.array(ys),history=A[:len(rows)],xref=xref,tref=tref,clock=he)
 result=dict(scope='bounded earlier-time H+RT preparation; prescribed EMLA and/or capacity prehistory are diagnostic, only capture mode is existing live first-law owner; not complete microscopic energy owner or full high-z RT',mode=mode,span=span,n=n,post=post,accepted=len(rows),status='COMPLETE' if len(rows)==len(he)-1 else 'REFUSED',pre=pre,rows=rows,failure=fail,geometry=geo,source_meta=meta,graph_paths=p.graph_paths,archive_sha=sha(p.archive),raw_sha=sha(raw),seconds=time.monotonic()-t0)
 put(out/'RESULT.json',result);print('DONE',tag,result['status'],len(rows),'failure',str(fail)[:400],flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('n',type=int);a.add_argument('mode',choices=['prescribed','capacity','capture']);a.add_argument('--span',type=float,default=.0006);a.add_argument('--post',type=int,default=1);v=a.parse_args();run(v.n,v.mode,v.span,v.post)
