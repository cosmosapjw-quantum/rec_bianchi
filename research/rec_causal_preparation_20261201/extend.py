"""Continue an evolved initial stock on the original receiving clock.
Refine post-preparation intervals without changing the prehistory representation.
Optional disjoint finite-atom passive return heat is a diagnostic, not replacement
of canonical effective successful capture or a completed microscopic owner.
"""
import argparse,json,math,time,sys
from pathlib import Path
import numpy as np
from functools import lru_cache
import causal_preparation as m
import atomic_return as atom
from scipy.interpolate import PchipInterpolator
from scipy.constants import k,e
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'r118c4bc_hot_capture'))
from thermal_math import thermal_balance

@lru_cache(maxsize=512)
def q_return(T,Tr):return atom.rates(8,T,Tr,128)['return_coefficient_eV_m3_s']

def prepare(label,steps,refine):
 source=D/label;raw=np.load(source/'RESULT.npz');j=json.loads((source/'RESULT.json').read_text());assert m.sha(source/'RESULT.npz')==j['raw_sha'];n=j['n'];assert j['accepted']>=n
 p=m.HotProblem(None,True);old=p.he.copy();u0=old[0];assert raw['u'][n]==u0 and steps<=len(old)-1
 after=np.r_[np.concatenate([np.linspace(l,r,refine,endpoint=False) for l,r in zip(old[:steps],old[1:steps+1])]),old[steps]]
 he=np.r_[raw['u'][:n],after];geo=m.geometry_and_graph(p,he)
 src=m.classical.source();p.gas=np.zeros((len(he),2));p.hist={'gas_T':np.zeros(len(he))};A=np.zeros((len(he)-1,p.nr,314,7));A[:n]=raw['history'][:n];y=raw['dy'][n].copy();x=float(raw['x'][n]);t=float(raw['T_K'][n]/3000)
 return p,src,A,n,x,t,y,geo,j['raw_sha']

def predictor(p,src,i,x,t):
 l,r=p.he[i-1:i+1];dt=r-l;Trl=p.Tr0*np.exp(-l);Trr=p.Tr0*np.exp(-r);z=np.expm1(-l)
 # Local EMLA derivative at actual gas, not archived x or T.
 dx=src.hydrogen_rhs_ln_a(z=z,x_HII=x,x_e=x,Tm_K=t*3000)*dt
 Tpred=max(min(Trr-(Trl-3000*t),Trr*(1-1e-12)),p.Ts[0])/3000
 p.hist['gas_T'][i]=Tpred*3000
 return x+dx,Tpred

def bind_return(p):
 base=p.live_block
 def block(i,xp,xn,tp,tn,J,yp,A,mode):
  z=base(i,xp,xn,tp,tn,J,yp,A,mode);l,r=p.he[i-1:i+1];u=(l+r)/2;dt=r-l;T=1500*(tp+tn);Tr=p.Tr0*np.exp(-u);x=(xp+xn)/2
  assert mode=='capture' and .1<=T/Tr<=1+1e-12
  ret=dt*p.nh0*np.exp(-3*u)*x*x/p.H(u)*q_return(T,Tr)
  owned=z['thermal']['owned']+ret
  z['thermal']=thermal_balance(xp,xn,tp,tn,dt,p.Tr0*np.exp(-l)/3000,p.Tr0*np.exp(-r)/3000,Tr,p.H(u),z['thermal']['recoil'],owned,p.ctx.model.f_he,p.m0.p.COMPTON_GAMMA_PER_T4_S_INV_K4)
  z['return_eV_H']=float(ret);return z
 p.live_block=block

def run(label,steps,refine,with_return):
 t0=time.monotonic();p,src,A,n,x,t,y,geo,pre_sha=prepare(label,steps,refine);tag=f'extend_{label.split("_s")[0]}_{steps}_r{refine}'+('_ret8' if with_return else '');out=D/tag;out.mkdir(exist_ok=False)
 if with_return:bind_return(p)
 xs=[x];ts=[t];ys=[y.copy()];rows=[];fail=None
 for i in range(n+1,len(p.he)):
  xpr,tpr=predictor(p,src,i,x,t);v,fail=m.solve_step(p,i,x,t,y,A,'capture',xpr,tpr)
  if v is None:break
  z=v['z'];x=v['x'];t=v['theta'];y=z['y'];A[i-1]=v['co'];xs.append(x);ts.append(t);ys.append(y.copy())
  rows.append(dict(i=i,u=float(p.he[i]),x=x,T_K=t*3000,Tr_K=float(p.Tr0*np.exp(-p.he[i])),thermal=z['thermal'],kinetic=z['kinetic'],return_eV_H=z.get('return_eV_H',0.),gas_residual=z['res'],min_stock=z['minimum'],number_ledger=z['number_ledger'],energy_ledger=z['energy_ledger'],calls=v['calls'],method=v['method'],limits=len(v['limits'])))
  if (i-n)%4==0 or i==n+1:print(tag,i-n,x,t*3000,rows[-1]['return_eV_H'],flush=True)
 raw=out/'RESULT.npz';np.savez_compressed(raw,u=p.he[n:n+len(rows)+1],x=np.array(xs),T_K=3000*np.array(ts),dy=np.array(ys),history=A[n:n+len(rows)],clock=p.he)
 report=dict(scope='live thermal capture continuation on original clock from bounded evolved preparation; optional n<=8 passive return heat only diagnostic, no complete atomic provider or full history',label=label,steps=steps,refine=refine,with_return=with_return,accepted=len(rows),status='COMPLETE' if len(rows)==steps*refine else 'REFUSED',rows=rows,failure=fail,pre_sha=pre_sha,raw_sha=m.sha(raw),graph_paths=p.graph_paths,geometry=geo,seconds=time.monotonic()-t0)
 m.put(out/'RESULT.json',report);print('DONE',tag,report['status'],len(rows),str(fail)[:350],flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('label');a.add_argument('steps',type=int);a.add_argument('refine',type=int);a.add_argument('--return8',action='store_true');v=a.parse_args();run(v.label,v.steps,v.refine,v.return8)
