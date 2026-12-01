"""Actual same-preparation finite-level comparison with a newly computed hot domain."""
import argparse,time,math,json
from pathlib import Path
import numpy as np
import causal_preparation as m
import extend,finite_provider as f
D=Path(__file__).resolve().parent

def run(N,steps,refine,splice):
 label='capacity_32_s0.0006_p1';p,src,A,n,x,t,y,geo,pre_sha=extend.prepare(label,steps,refine);tab=f.bind(p,N,ret=True);src=p.ctx.model
 start=n;boundary_sha=None
 if splice:
  # Exact last accepted canonical prefix from the same preparation and clock.
  assert refine==1 and steps>13
  path=D/'extend_capacity_32_16_r1/RESULT.npz';j=json.loads(path.with_suffix('.json').read_text());raw=np.load(path);boundary_sha=m.sha(path);assert boundary_sha==j['raw_sha'] and j['accepted']==13
  assert np.array_equal(raw['u'],p.he[n:n+14]);x=float(raw['x'][-1]);t=float(raw['T_K'][-1]/3000);y=raw['dy'][-1].copy();A[n:n+13]=raw['history'];start+=13
 tag=f'finite_N{N}_{steps}_r{refine}'+('_splice13' if splice else '');out=D/tag;out.mkdir(exist_ok=False);xs=[x];ts=[t];ys=[y.copy()];rows=[];fail=None;t0=time.monotonic()
 for i in range(start+1,len(p.he)):
  l,r=p.he[i-1:i+1];Trl=p.Tr0*np.exp(-l);Trr=p.Tr0*np.exp(-r);dt=r-l
  dx=src.hydrogen_rhs_ln_a(z=np.expm1(-l),x_HII=x,x_e=x,Tm_K=t*3000)*dt;tpred=(Trr+(t*3000-Trl))/3000;p.hist['gas_T'][i]=tpred*3000
  v,fail=m.solve_step(p,i,x,t,y,A,'capture',x+dx,tpred)
  if v is None:break
  z=v['z'];x=v['x'];t=v['theta'];y=z['y'];A[i-1]=v['co'];xs.append(x);ts.append(t);ys.append(y.copy());rows.append(dict(i=i,u=float(r),x=x,T_K=t*3000,Tr_K=Trr,ratio=t*3000/Trr,thermal=z['thermal'],kinetic=z['kinetic'],return_eV_H=z['return_eV_H'],gas_residual=z['res'],min_stock=z['minimum'],number_ledger=z['number_ledger'],energy_ledger=z['energy_ledger'],method=v['method'],limits=len(v['limits'])))
  if (i-start)%4==0 or i==start+1:print(tag,i-start,x,t*3000,t*3000-Trr,flush=True)
 raw=out/'RESULT.npz';np.savez_compressed(raw,u=p.he[start:start+len(rows)+1],x=xs,T_K=3000*np.array(ts),dy=ys,history=A[start:start+len(rows)],clock=p.he)
 j=dict(scope='finite-n E1 effective rates on both sides of equilibrium, same prepared initial stock, inherited canonical ground/two-photon line transport, independent finite return heat, not canonical infinite-level replacement',N=N,steps=steps,refine=refine,splice=splice,boundary_sha=boundary_sha,pre_sha=pre_sha,table_sha=m.sha(D/f'FINITE_{N}_TABLE.npz'),graph_paths=p.graph_paths,accepted=len(rows),requested=len(p.he)-1-start,status='COMPLETE' if len(rows)==len(p.he)-1-start else 'REFUSED',rows=rows,failure=fail,raw_sha=m.sha(raw),seconds=time.monotonic()-t0)
 m.put(out/'RESULT.json',j);print('DONE',tag,j['status'],len(rows), 'hot steps',sum(v['ratio']>1 for v in rows),str(fail)[:350],flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('N',type=int);p.add_argument('steps',type=int);p.add_argument('refine',type=int);p.add_argument('--splice',action='store_true');v=p.parse_args();run(v.N,v.steps,v.refine,v.splice)
