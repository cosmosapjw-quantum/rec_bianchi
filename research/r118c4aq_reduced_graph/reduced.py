"""Positive endpoint graph and exact affine moment Galerkin comparison, frozen physical COM graph."""
import numpy as np,math,json,hashlib,time,sys
from pathlib import Path
from scipy.linalg import block_diag
D=Path(__file__).resolve().parent;P=D.parent/'r118c4ao_event_nodes';Q=D.parent/'r118c4ap_adaptive_moments'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def put(p,v):p.write_text(json.dumps(v,indent=2,allow_nan=False)+'\n')
def build(x,p,C,m,groups):
 N=len(x);H=np.zeros((N,2*len(groups)));X=[];sides=[]
 for i,g in enumerate(groups):
  l,r=x[g[0]],x[g[-1]];assert r>l
  z=(x[g]-l)/(r-l);assert np.all((z>=0)&(z<=1));H[g,2*i]=1-z;H[g,2*i+1]=z;X.extend([l,r]);assert np.all(g<m) or np.all(g>=m);sides.extend([int(g[0]>=m)]*2)
 X=np.array(X);sides=np.array(sides);assert np.max(abs(H.sum(1)-1))<1e-15 and np.max(abs(H@X-x))<1e-12
 # full generator for N, not an activity matrix
 full=np.zeros((N,N));full[:m,m:]=C;full[m:,:m]=C.T;D0=full.sum(1);L0=full/p[None,:];np.fill_diagonal(L0,-D0/p)
 q=H.T@p;G=H.T@full@H
 # since bins never cross interface, no same-side edges.
 assert np.max(abs(G-G.T))<1e-13*max(G.max(),1e-300);G=(G+G.T)/2
 np.fill_diagonal(G,0);assert np.all(G>=0)
 L=G/q[None,:];np.fill_diagonal(L,-G.sum(0)/q)
 B=p[:,None]*H/q[None,:]
 # Exact two-moment right inverse: block diagonal positive-definite Gram, not positivity preserving globally.
 blocks=[H[g,2*i:2*i+2].T@(p[g,None]*H[g,2*i:2*i+2]) for i,g in enumerate(groups)]
 inv=block_diag(*[np.linalg.inv(a) for a in blocks]);A=(p[:,None]*H)@inv
 LA=H.T@L0@A
 assert np.max(abs(H.T@A-np.eye(len(q))))<2e-12
 assert np.max(abs(L@q))<1e-12*max(np.max(abs(G)),1e-300)
 assert np.max(abs(L.sum(0)))<1e-12*max(np.max(abs(L)),1e-300)
 assert np.max(abs(LA.sum(0)))<1e-12*max(np.max(abs(LA)),1e-300)
 return dict(H=H,X=X,p=q,G=G,L=L,Lfull=L0,positive_lift=B,affine_lift=A,LA=LA,sides=sides)
def full_flux(C,p,n,m):
 a=n[:m]/p[:m];b=n[m:]/p[m:];return C*(b[None,:]-a[:,None])
def gross(C,p,n,x,m):
 F=full_flux(C,p,n,m);return float(abs(F).sum()),float(np.sum(abs((x[:m,None]-x[None,m:])*F)))
def static(r,x,p,C,n,m):
 H,X,q,G,L,LF,B,A,LA,s=[r[k] for k in ['H','X','p','G','L','Lfull','positive_lift','affine_lift','LA','sides']]
 y=H.T@n;f=LF@n;target=H.T@f;gn,ge=gross(C,p,n,x,m);out={}
 for name,L0,bs in [('positive',L,B),('affine',LA,A)]:
  dy=L0@y;lift=bs@y
  out[name]=dict(number_flux_error=float(abs(np.sum(dy[s==0])-np.sum(f[:m]))/max(gn,1e-300)),energy_flux_error=float(abs(X@dy-x@f)/max(ge,1e-300)),moment_action_L1=float(np.sum(abs(dy-target))/max(np.sum(abs(target)),1e-300)),lift_stock_L1=float(np.sum(abs(lift-n))/np.sum(n)),lift_energy_error=float(X@y-x@lift),lift_moment_defect=float(np.sum(abs(H.T@lift-y))),lift_min=float(lift.min()),affine_positive=bool(np.all(lift>=0)))
 return out
def evo(L,n,x,steps,T,lift=None):
 dt=T/steps;v=n.copy();e0=float(x@v);n0=float(v.sum());mat=0.;rows=[];ok=True
 for i in range(steps):
  f=L@v;w=v+dt*f
  m=float(w.min());lm=float((lift@w).min()) if lift is not None else m
  mat-=dt*float(x@f);rows.append([float(w.sum()-n0),float(x@w-e0+mat),mat,m,lm])
  v=w
  if m<0 or lm<0:ok=False;break
 return v,np.array(rows),ok
def hot(L,n,steps,T):
 v=n.copy();dt=T/steps
 for _ in range(steps):v=v+dt*(L@v)
 return v
def bench(a,b,n,y,T,steps=64):
 # matched step count; interleaved single-thread wall timings, 20 repeats.
 for _ in range(2):hot(a,n,steps,T);hot(b,y,steps,T)
 ts=[[],[]]
 for k in range(20):
  for i in [k%2,1-k%2]:
   L,z=[(a,n),(b,y)][i];t=time.perf_counter();w=hot(L,z,steps,T);ts[i].append(time.perf_counter()-t)
 return dict(full_median_s=float(np.median(ts[0])),reduced_median_s=float(np.median(ts[1])),speedup=float(np.median(ts[0])/np.median(ts[1])),full_times=ts[0],reduced_times=ts[1])
def main():
 raw=np.load(P/'GRAPH_fine.npz');x=raw['x'];m=int(raw['inner_count']);scale=float(raw['scale']);ep=float(raw['energy_offset_eV']);p=raw['Pi']/scale;C=raw['C']/scale;N=raw['N0']/scale;hold=raw['N32']/scale;n8=raw['N8']/scale;T=10/max(np.r_[C.sum(1),C.sum(0)]/p);parts=json.loads((Q/'PARTITIONS.json').read_text());parts.pop('base39_degree2')
 records={};out={};ref={}
 for name,v in parts.items():
  t=time.monotonic();gs=[np.array(g) for g in v['groups']];assert np.array_equal(np.sort(np.concatenate(gs)),np.arange(len(x)))
  r=build(x,p,C,m,gs);setup=time.monotonic()-t;H,X,L,LF,LA,B,A=[r[k] for k in ['H','X','L','Lfull','LA','positive_lift','affine_lift']];y=H.T@N
  assert abs(float(y.sum()-N.sum()))<1e-13 and abs(float(X@y-x@N))<1e-13
  # actual positive aggregated system and affine moment candidate, no full graph in hot loops
  stats={label:static(r,x,p,C,n,m) for label,n in [('initial',N),('train8',n8),('heldout32',hold)]}
  dyn={}
  for label,L0,lift in [('positive',L,None),('affine',LA,A)]:
   vals=[]
   for k in [16,32,64]:
    if k not in ref:
     z,ll,ok=evo(LF,N,x,k,T);assert ok;ref[k]=(z,ll)
    z,ll,ok=evo(L0,y,X,k,T,lift);z0,lr=ref[k];out[f'{name}_{label}_{k}']=z;out[f'{name}_{label}_{k}_ledger']=ll
    vals.append(dict(steps=k,completed=len(ll),positive=ok,number_defect=float(abs(ll[:,0]).max()),energy_balance_defect=float(abs(ll[:,1]).max()),min_endpoint=float(ll[:,3].min()),min_lift=float(ll[:,4].min()),energy_error_eV_H=float(abs(X@z-x@z0)*ep*scale) if ok else None,moment_L1=float(np.sum(abs(z-H.T@z0))) if ok else None,matter_energy_eV_H=float(ll[-1,2]*ep*scale),ref_matter_energy_eV_H=float(lr[-1,2]*ep*scale)))
   dyn[label]=vals
  off=LA.copy();np.fill_diagonal(off,0);records[name]=dict(groups=len(gs),reduced_nodes=len(y),full_nodes=len(x),setup_s=setup,positive_exit_ratio=float(max(-L.diagonal())/max(-LF.diagonal())),affine_negative_offdiagonal=int(np.count_nonzero(off<0)),static=stats,dynamics=dyn,benchmark=bench(LF,L,N,y,T),affine_benchmark=bench(LF,LA,N,y,T) if dyn['affine'][-1]['positive'] else None)
  out.update({f'{name}_{k}':v for k,v in r.items() if k!='Lfull'});print(name,records[name]['benchmark']['speedup'],dyn['positive'][-1],dyn['affine'][-1],flush=True)
 for k,(z,ll) in ref.items():out[f'full_{k}']=z;out[f'full_{k}_ledger']=ll
 np.savez_compressed(D/'REDUCED.npz',**out);put(D/'RESULT.json',dict(scope='actual frozen C4AO graph, precompiled positive endpoint generator and affine moment candidate, same explicit full graph benchmark; timing excludes setup and lift; no time-dependent native closure',source_sha=sha(P/'GRAPH_fine.npz'),partition_sha=sha(Q/'PARTITIONS.json'),raw_sha=sha(D/'REDUCED.npz'),T_seconds=T,records=records))
if __name__=='__main__':main()
