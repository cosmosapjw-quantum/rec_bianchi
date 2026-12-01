"""Full live finite-n prehistory from independent EMLA gas and earlier Planck departure.
No capacity owner at any step. Bounded local start, not genuine primordial RT history.
"""
from pathlib import Path
import argparse,json,math,time
import numpy as np
from scipy.interpolate import PchipInterpolator
import causal_preparation as m
import finite_provider as f
D=Path(__file__).resolve().parent

def run(N,n,span,post):
 start=time.monotonic();p=m.HotProblem(None,True);old=p.he.copy();u0=old[0];he=np.r_[np.linspace(u0-span,u0,n+1),old[1:post+1]];geo=m.geometry_and_graph(p,he);src0=m.classical.source();gas,meta=m.classical.run(src0,'emla',method='Radau',tol=1e-11,u1=float(he[-1]),nq=2001);xr=PchipInterpolator(gas['u'],gas['x'])(he);tr=PchipInterpolator(gas['u'],gas['tm'])(he)
 p.gas=np.c_[xr,tr/3000];p.hist={'gas_T':tr.copy()};tab=f.bind(p,N,ret=True);src=p.ctx.model;A=np.zeros((len(he)-1,p.nr,314,7));x=float(xr[0]);t=float(tr[0]/3000);y=np.zeros(len(p.x));xs=[x];ts=[t];ys=[y.copy()];rows=[];fail=None;tag=f'finite_pre_N{N}_{n}_p{post}';out=D/tag;out.mkdir(exist_ok=False)
 for i in range(1,len(he)):
  l,r=he[i-1:i+1];Trl=p.Tr0*np.exp(-l);Trr=p.Tr0*np.exp(-r);dt=r-l
  dx=src.hydrogen_rhs_ln_a(z=np.expm1(-l),x_HII=x,x_e=x,Tm_K=t*3000)*dt;tp=(Trr+t*3000-Trl)/3000;p.hist['gas_T'][i]=tp*3000
  v,fail=m.solve_step(p,i,x,t,y,A,'capture',x+dx,tp)
  if v is None:break
  z=v['z'];x=v['x'];t=v['theta'];y=z['y'];A[i-1]=v['co'];xs.append(x);ts.append(t);ys.append(y.copy());rows.append(dict(i=i,u=float(r),x=x,T_K=t*3000,Tr_K=Trr,ratio=t*3000/Trr,thermal=z['thermal'],kinetic=z['kinetic'],return_eV_H=z['return_eV_H'],gas_residual=z['res'],min_stock=z['minimum'],number_ledger=z['number_ledger'],energy_ledger=z['energy_ledger'],method=v['method'],limits=len(v['limits']),departure_photons_per_H=float(math.fsum(y)*p.scale)))
  if i==1 or i%4==0 or i==n:print(tag,i,x,t*3000,t*3000-Trr,flush=True)
 raw=out/'RESULT.npz';np.savez_compressed(raw,u=he[:len(rows)+1],x=xs,T_K=3000*np.array(ts),dy=ys,history=A[:len(rows)],clock=he)
 j=dict(scope='actual full live finite-n capture and passive-return prehistory from earlier local zero-departure, independent EMLA gas only as starting matter state; prescribed geometry, truncated atomic model, no primordial full RT claim',N=N,n=n,post=post,span=span,accepted=len(rows),requested=len(he)-1,status='COMPLETE' if len(rows)==len(he)-1 else 'REFUSED',rows=rows,failure=fail,geometry=geo,source_meta=meta,graph_paths=p.graph_paths,table_sha=m.sha(D/f'FINITE_{N}_TABLE.npz'),raw_sha=m.sha(raw),seconds=time.monotonic()-start)
 m.put(out/'RESULT.json',j);print('DONE',tag,j['status'],len(rows),'hot steps',sum(v['ratio']>1 for v in rows),str(fail)[:350],flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('N',type=int);p.add_argument('n',type=int);p.add_argument('--span',type=float,default=.0006);p.add_argument('--post',type=int,default=16);v=p.parse_args();run(v.N,v.n,v.span,v.post)
