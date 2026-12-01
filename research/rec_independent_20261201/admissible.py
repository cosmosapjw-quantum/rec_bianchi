"""Bounded positive-domain root sampling, isolated from the canonical solver.
No guarantee of a global bracket; failed probes are logged and not accepted."""
import math,sys,json,argparse
from pathlib import Path
import numpy as np
from scipy.optimize import brentq
import startup as m
D=Path(__file__).resolve().parent
def trial(self,i,xp,tp,yp,A,mode,eta=1.):
 self.eta=eta;assert eta==1.
 J=np.einsum('kjm,mrc->kjrc',self.m0.L,self.moments(i,A));lo,hi=self.domain(i,tp)
 if not lo<hi:return None,dict(reason='empty native domain',step=i)
 cache={};samples=[];fail=[];calls=0
 def at(tn):
  nonlocal calls
  tn=float(tn)
  if tn in cache:return cache[tn]
  tried={}
  def fn(x):
   nonlocal calls
   x=float(x)
   if x in tried:return tried[x]
   if not 0<x<1:raise ValueError('gas outside simplex')
   calls+=1
   try:z=self.live_block(i,xp,x,tp,tn,J,yp,A,mode);tried[x]=z;return z
   except (ValueError,AssertionError,FloatingPointError) as ex:
    fail.append(dict(T_K=3000*tn,x=x,reason=repr(ex)));raise
  def safe(x):
   try:return fn(x)
   except (ValueError,AssertionError,FloatingPointError):return None
  base=safe(xp)
  if base is None:raise ValueError('INVALID_STOCK_AT_PREVIOUS_GAS')
  center=xp-base['res']
  eps=max(2*abs(base['res']),1e-8)
  # Start near actual gas predictor, not arbitrary ±.002, and expand if necessary.
  for x in [center,center-eps*.1,center+eps*.1,center-eps,center+eps,xp-eps,xp+eps]:
   if 0<x<1:safe(x)
  for j in range(4):
   keys=sorted(tried)
   for a,b in zip(keys,keys[1:]):
    if tried[a]['res']*tried[b]['res']<=0:
     try:
      xn=brentq(lambda x:fn(x)['res'],a,b,xtol=5e-15,rtol=1e-14);z=fn(xn)
      assert abs(z['res'])<1e-13
      samples.append(dict(T_K=3000*tn,x=xn,Rtheta=z['thermal']['Rtheta'],energy=z['thermal']['energy'],capture=z['kinetic'],min_stock=z['minimum']))
      cache[tn]=(xn,z);return cache[tn]
     except (ValueError,AssertionError,FloatingPointError):continue
   eps*=2
   for x in [center-eps,center+eps]:
    if 0<x<1:safe(x)
  raise ValueError('NO_ADMISSIBLE_GAS_BRACKET')
 def probe(tn):
  try:return at(tn)
  except (ValueError,AssertionError,FloatingPointError) as ex:
   fail.append(dict(T_K=tn*3000,reason=repr(ex)));return None
 def pair():
  for a,b in zip(sorted(cache),sorted(cache)[1:]):
   if cache[a][1]['thermal']['Rtheta']*cache[b][1]['thermal']['Rtheta']<=0:
    try:
     tn=brentq(lambda q:at(q)[1]['thermal']['Rtheta'],a,b,xtol=5e-15,rtol=1e-14)
     xn,z=at(tn);co,ls,mi=self.reconstruct(i,z['O']);th=z['thermal']
     assert abs(th['Rtheta'])<5e-12 and abs(th['identity_defect'])<1e-13 and z['minimum']>0
     assert abs(th['energy'])<5e-14 or abs(th['energy'])/max(abs(th['delta_thermal'])+abs(th['compton'])+abs(th['adiabatic'])+abs(th['recoil']),1e-300)<1e-8
     return dict(x=xn,theta=tn,z=z,co=co,limits=ls,calls=calls,domain=[lo*3000,hi*3000],invalid=fail)
    except (ValueError,AssertionError,FloatingPointError) as ex:fail.append(dict(reason='ROOT:'+repr(ex)))
  return None
 # Most physically relevant neighborhood first; this does not certify all of [lo,hi].
 for tn in [hi,max(lo,min(hi,tp)),max(lo,hi-.04/3000),max(lo,hi-.15/3000),max(lo,hi-1./3000)]:
  probe(tn);v=pair()
  if v is not None:return v,None
 # Only if needed: broad domain probes; preserve failures.
 for tn in [lo,lo+.25*(hi-lo),lo+.5*(hi-lo),lo+.75*(hi-lo)]:
  probe(tn);v=pair()
  if v is not None:return v,None
 return None,dict(step=i,reason='NO_BRACKET_IN_SAMPLED_ADMISSIBLE_DOMAIN',domain_K=[lo*3000,hi*3000],samples=samples,invalid_probes=fail,block_calls=calls)
def fixed(p,x,t,A):
 r=json.loads((D/'capture_1_prepared.json').read_text());z=np.load(D/'capture_1_prepared.npz');a=z['dy'][0]
 assert float(z['x'][0])==x and abs(float(z['T_K'][0])-3000*t)<1e-12
 return a.copy(),dict(r['stationary'],scope='identical C3 n=1 stationary initial stock reused by raw SHA; not recomputed at finer step',initial_stock_raw_sha=m.sha(D/'capture_1_prepared.npz'))
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('n',type=int);a.add_argument('--prepared',action='store_true');q=a.parse_args()
 m.D=D/'admissible';m.D.mkdir(exist_ok=True)
 if q.prepared:
  m.frozen_stationary=fixed
  # Common stock comparison uses original accepted solver, independent of new sampling.
 else:m.HotProblem.trial=trial
 m.run(q.n,'capture',q.prepared)
