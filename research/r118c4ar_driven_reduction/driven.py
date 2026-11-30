"""Open exterior reservoir on actual native snapshot coefficient knots. Full diagonal BE vs reduced 2x2 BE."""
from pathlib import Path
import numpy as np,math,json,time,hashlib
D=Path(__file__).resolve().parent;P=D.parent/'r118c4ao_event_nodes';Q=D.parent/'r118c4ap_adaptive_moments';R=D.parent/'r118c4aq_reduced_graph'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def put(p,v):p.write_text(json.dumps(v,indent=2,allow_nan=False)+'\n')
def endpoint_lift(y,groups,n):
 v=np.zeros(n);assert len(y)==2*len(groups) and np.all(y>=0)
 for i,g in enumerate(groups):v[g[0]],v[g[-1]]=y[2*i:2*i+2]
 return v
def guard(y,G):
 return bool(np.all(y>=0) and np.all(np.einsum('gij,gj->gi',G,y.reshape(-1,2))>=0))
def coeff_at(t,ts,knots):
 i=np.searchsorted(ts,t,side='right')-1;i=np.clip(i,0,len(ts)-2);f=(t-ts[i])/(ts[i+1]-ts[i]);assert -1e-12<=f<=1+1e-12
 return [(1-f)*a+f*b for a,b in zip(knots[i],knots[i+1])]
def clock(us,H):
 out=[0.]
 for a,b,h0,h1 in zip(us[:-1],us[1:],H[:-1],H[1:]):
  du=b-a;d=math.log(h1/h0);out.append(out[-1]+du/h0*(-math.expm1(-d)/d if d else 1.))
 return np.asarray(out)
def prep(x,groups,p,coeff):
 m=len(x);H=np.zeros((m,2*len(groups)));A=np.zeros_like(H);X=[];G=[]
 for i,g in enumerate(groups):
  f=(x[g]-x[g[0]])/(x[g[-1]]-x[g[0]]);M=np.c_[1-f,f];H[g,2*i:2*i+2]=M
  B=p[g,None]*M;B=B@np.linalg.inv(M.T@B);A[g,2*i:2*i+2]=B
  X.extend(x[g[[0,-1]]]);G.append(B[[0,-1]])
 X=np.asarray(X);G=np.asarray(G);assert np.max(abs(H.T@A-np.eye(len(X))))<2e-12 and np.max(abs(H@X-x))<1e-12
 knots=[]
 for d,b,K,h in coeff:
  mat=H.T@(d[:,None]*A);blocks=np.array([mat[2*i:2*i+2,2*i:2*i+2] for i in range(len(groups))])
  assert np.count_nonzero(mat)==np.count_nonzero(blocks)
  knots.append([blocks,H.T@b,K@A,h])
 return H,A,X,G,knots
def solve2(M,rhs):
 a,b,c,d=M[:,0,0],M[:,0,1],M[:,1,0],M[:,1,1];det=a*d-b*c
 assert np.all(det>0)
 return np.c_[(d*rhs[:,0]-b*rhs[:,1])/det,(-c*rhs[:,0]+a*rhs[:,1])/det].ravel()
def integrate_full(n,x,knots,ts,steps,ledger=True):
 v=n.copy();dt=ts[-1]/steps;E=0.;bathN=0.;bathU=0.;rows=[]
 for i in range(1,steps+1):
  d,b,K,h=coeff_at(dt*i,ts,knots);z=(v+dt*b)/(1+dt*d);assert np.all(z>0)
  f=z-v;Q=dt*(h-K@z);bathN-=float(f.sum());bathU+=Q-float(x@f);E+=Q;v=z
  if ledger:rows.append([i*dt,math.fsum(v),float(x@v),bathN,bathU,E,float(v.min())])
 return v,np.array(rows),0
def integrate_reduced(y,x,H,A,X,G,groups,coeff,red,ts,steps,ledger=True):
 v=y.copy();dt=ts[-1]/steps;E=0.;bathN=0.;bathU=0.;rows=[];fallback=0
 for i in range(1,steps+1):
  M,b,K,h=coeff_at(dt*i,ts,red);oldok=guard(v,G)
  rhs=(v+dt*b).reshape(-1,2);z=solve2(np.eye(2)[None,:,:]+dt*M,rhs);ok=oldok and guard(z,G)
  if not ok:
   # exact physical moment fallback at step entrance; no clipping.
   n=A@v if oldok else endpoint_lift(v,groups,len(x));assert np.all(n>=0) and np.max(abs(H.T@n-v))<2e-12*max(v.max(),1e-300)
   d,bs,ks,hs=coeff_at(dt*i,ts,coeff);n1=(n+dt*bs)/(1+dt*d);assert np.all(n1>0)
   z=H.T@n1;Q=dt*(hs-ks@n1);fallback+=1
  else:Q=dt*(h-K@z)
  f=z-v;bathN-=float(f.sum());bathU+=Q-float(X@f);E+=Q;v=z
  if ledger:rows.append([i*dt,math.fsum(v),float(X@v),bathN,bathU,E,float(v.min()),int(not ok)])
 return v,np.array(rows),fallback
def bench(full,red,repeat=12):
 times=[[],[]]
 for k in range(repeat):
  for i in [k%2,1-k%2]:
   t=time.perf_counter();[full,red][i]();times[i].append(time.perf_counter()-t)
 m=[float(np.median(v)) for v in times]
 return dict(full_median_s=m[0],reduced_median_s=m[1],speedup=m[0]/m[1],full_times=times[0],reduced_times=times[1])
def main():
 g=np.load(P/'GRAPH_fine.npz');m=int(g['inner_count']);x=g['x'][:m];ep=float(g['energy_offset_eV']);scale=float(g['scale']);snap=[dict(np.load(D/f'KNOT_{z}.npz')) for z in [1300,1100,900]];meta=[json.loads((D/f'KNOT_{z}.json').read_text()) for z in [1300,1100,900]]
 for j,v in enumerate(snap):assert np.array_equal(v['x'],g['x']) and meta[j]['raw_sha']==sha(D/f"KNOT_{[1300,1100,900][j]}.npz")
 ts=clock([v['u'] for v in meta],[v['Hubble'] for v in meta]);short=ts/ts[-1]*(10/max(v['max_exit'] for v in meta));coeff=[[v['d'],v['b']/scale,v['K'],float(v['H'])/scale] for v in snap];n=snap[0]['N'][:m]/scale
 p=snap[1]['Pi'][:m]/scale;parts=json.loads((Q/'PARTITIONS.json').read_text());rows=[];raw={};setup=[]
 # middle snapshot not used in a two-endpoint interpolation; quantify defect on raw middle.
 end=coeff_at(ts[1],ts[[0,-1]],[coeff[0],coeff[-1]])
 interp=[float(np.linalg.norm(a-b)/max(np.linalg.norm(b),1e-300)) for a,b in zip(end,coeff[1])]
 for name in ['base39','uniform78','adaptive156','uniform156']:
  groups=[np.array(a) for a in parts[name]['groups'] if a[0]<m];assert np.array_equal(np.sort(np.concatenate(groups)),np.arange(m))
  t=time.monotonic();H,A,X,G,red=prep(x,groups,p,coeff);setup_s=time.monotonic()-t;y=H.T@n;assert abs(X@y-x@n)<1e-12
  raw.update({name+'_H':H,name+'_A':A,name+'_X':X,name+'_G':G})
  for lane,times in [('physical',ts),('relaxation_ramp',short)]:
   for k in [16,32,64,128]:
    full=integrate_full(n,x,coeff,times,k);red0=integrate_reduced(y,x,H,A,X,G,groups,coeff,red,times,k)
    fv,fl,_=full;rv,rl,count=red0;assert len(fl)==len(rl)==k
    for l,n0,e0 in [(fl,n.sum(),x@n),(rl,y.sum(),X@y)]:
     assert np.max(abs(l[:,1]+l[:,3]-n0))<1e-10*max(1.,np.max(abs(l[:,1])))
     assert np.max(abs(l[:,2]+l[:,4]-e0-l[:,5]))<1e-9*max(1.,np.max(abs(l[:,5])))
    d=abs(rl[-1,5]-fl[-1,5]);rows.append(dict(name=name,clock=lane,steps=k,states=len(y),fallback=count,setup_s=setup_s,moment_L1=float(np.sum(abs(rv-H.T@fv))),recoil_full_eV_H=float(fl[-1,5]*ep*scale),recoil_reduced_eV_H=float(rl[-1,5]*ep*scale),recoil_abs_error=float(d*ep*scale),relative_recoil=float(d/max(abs(fl[-1,5]),1e-300)),min_stock=float(rl[:,6].min()*scale),number_defect=float(np.max(abs(rl[:,1]+rl[:,3]-y.sum()))),energy_defect=float(np.max(abs(rl[:,2]+rl[:,4]-X@y-rl[:,5])))))
    raw[f'{name}_{lane}_{k}_full']=fv;raw[f'{name}_{lane}_{k}_reduced']=rv;raw[f'{name}_{lane}_{k}_full_ledger']=fl;raw[f'{name}_{lane}_{k}_reduced_ledger']=rl
   # matched step cost, full optimized diagonal, guard and fallback included.
   rows[-1]['timing']=bench(lambda:integrate_full(n,x,coeff,times,128,False),lambda:integrate_reduced(y,x,H,A,X,G,groups,coeff,red,times,128,False))
  # independent forced realizability stress: concentrate a real bin's stock at its rightmost node.
  j=next(i for i in range(len(groups)) if len(groups[i])>=4 and np.any(G[i]<0));stress=y.copy();mass=stress[2*j:2*j+2].sum();stress[2*j:2*j+2]=[0,mass];assert not guard(stress,G)
  n0=endpoint_lift(stress,groups,m);assert np.max(abs(H.T@n0-stress))<1e-13
  sv,sl,nf=integrate_reduced(stress,x,H,A,X,G,groups,coeff,red,short,64);assert nf>=1 and np.all(sv>=0)
  setup.append(dict(name=name,stress_bin=j,stress_mass=float(mass*scale),fallback_steps=nf,moment_parity=float(np.max(abs(H.T@n0-stress))),final_number_defect=float(abs(sl[-1,1]+sl[-1,3]-stress.sum())),final_energy_defect=float(abs(sl[-1,2]+sl[-1,4]-X@stress-sl[-1,5]))))
  print(name,rows[-1],setup[-1],flush=True)
 np.savez_compressed(D/'DRIVEN.npz',**raw);put(D/'RESULT.json',dict(scope='actual native snapshot z1300/1100/900 physical cross graph, fixed physical frequency chart; coefficient interpolation in approximate proper clock with prescribed outer reservoir; no expansion or autonomous source/gas feedback; relaxation ramp artificially shortened',knots=meta,clock_seconds=ts.tolist(),ramp_seconds=short.tolist(),middle_endpoint_interpolation_relative=interp,rows=rows,stress=setup,raw_sha=sha(D/'DRIVEN.npz')))
if __name__=='__main__':main()
