"""Native 313-channel preparation with prescribed EMLA gas; subsequent live root."""
import argparse,json,time,math,traceback
from pathlib import Path
import numpy as np
from scipy.interpolate import PchipInterpolator
from clock_probe import bind,m
import extend
D=Path(__file__).resolve().parent
def run(span,n,limit):
 t0=time.monotonic();out=D/(f'native_{span:g}' + ('_fine' if n!=math.ceil(span/3e-5) else ''));out.mkdir(exist_ok=True)
 p=m.HotProblem(None,True);geo=bind(p,span,n);he=p.he
 src=m.classical.source();gas,meta=m.classical.run(src,'emla',method='Radau',tol=1e-11,u1=float(he[-1]),nq=4001)
 xref=PchipInterpolator(gas['u'],gas['x'])(he);tref=PchipInterpolator(gas['u'],gas['tm'])(he)
 p.gas=np.c_[xref,tref/3000];p.hist={'gas_T':tref.copy()};A=np.zeros((len(he)-1,p.nr,314,7))
 x=float(xref[0]);t=float(tref[0]/3000);y=np.zeros(len(p.x));xs=[x];ts=[t*3000];ys=[y.copy()];rows=[];fail=None
 for i in range(1,len(he)):
  if time.monotonic()-t0>limit:fail=dict(step=i,reason='WALL_CAP');break
  try:
   if i<=n:
    xn=float(xref[i]);tn=float(tref[i]/3000)
    J=np.einsum('kjm,mrc->kjrc',p.m0.L,p.moments(i,A))
    z=p.live_block(i,x,xn,t,tn,J,y,A,'capture')
    co,ls,mi=p.reconstruct(i,z['O']);calls=1;method='prescribed EMLA'
   else:
    xp,tp=extend.predictor(p,src,i,x,t)
    v,fail=m.solve_step(p,i,x,t,y,A,'capture',xp,tp)
    if v is None:break
    z=v['z'];xn=v['x'];tn=v['theta'];co=v['co'];ls=v['limits'];calls=v['calls'];method=v['method']
   assert np.all(np.isfinite(co)) and z['minimum']>0
  except (ValueError,AssertionError,FloatingPointError,RuntimeError) as ex:
   fail=dict(step=i,reason=repr(ex),trace=traceback.format_exc());break
  A[i-1]=co;y=z['y'];x=xn;t=tn;xs.append(x);ts.append(t*3000);ys.append(y.copy())
  row=dict(i=i,u=float(he[i]),method=method,x=x,T_K=t*3000,Tr_K=float(p.Tr0*np.exp(-he[i])),gas_residual=z['res'],thermal=z['thermal'],kinetic=z['kinetic'],min_stock=z['minimum'],number_ledger=z['number_ledger'],energy_ledger=z['energy_ledger'],calls=calls,limits=len(ls),departure_photons_per_H=float(math.fsum(y)*p.scale))
  rows.append(row)
  if i==1 or i%32==0 or i>=n:print(span,i,method,x,t*3000,flush=True)
 raw=out/'RESULT.npz'
 np.savez_compressed(raw,u=he[:len(rows)+1],x=xs,T_K=ts,dy=ys,history=A[:len(rows)],clock=he,xref=xref,tref=tref)
 result=dict(scope='prescribed independent EMLA gas, original geometry anchor, evolved native radiation preparation; subsequent live original capture; not full autonomous early gas',span=span,n=n,post=16,accepted=len(rows),prepared=min(n,len(rows)),live=max(0,len(rows)-n),status='COMPLETE' if len(rows)==len(he)-1 else 'REFUSED_OR_CENSORED',failure=fail,geometry=geo,source_meta=meta,graph_paths=p.graph_paths,raw_sha=m.sha(raw),rows=rows,seconds=time.monotonic()-t0)
 m.put(out/'RESULT.json',result);print('DONE',span,result['status'],result['prepared'],result['live'],str(fail)[:200],flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('span',type=float);a.add_argument('--limit',type=float,default=420);a.add_argument('--n',type=int);v=a.parse_args();run(v.span,v.n or math.ceil(v.span/3e-5),v.limit)
