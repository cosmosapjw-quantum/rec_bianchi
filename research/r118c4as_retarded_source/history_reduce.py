"""Dense actual outgoing source samples and sparse physical kernel knots, fixed-chart cross-only bath."""
from pathlib import Path
import numpy as np,math,json,hashlib,time,sys
from scipy.constants import h,k,c,e
D=Path(__file__).resolve().parent;P=D.parent/'r118c4ao_event_nodes';PARTS=D.parent/'r118c4ap_adaptive_moments';sys.path.insert(0,str(D.parent/'r118c4ar_driven_reduction'));from driven import clock,endpoint_lift,guard,solve2
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def put(p,v):p.write_text(json.dumps(v,indent=2,allow_nan=False)+'\n')
def coeff(C,p,act,x,y):
 dx=x[:,None]-y[None,:]
 return C.sum(1)/p,C@act,np.sum(dx*C,axis=1)/p,float(np.sum(dx*C*act[None,:]))
def lift(x,groups,p):
 m=len(x);r=2*len(groups);H=np.zeros((m,r));A=np.zeros_like(H);G=[];X=[]
 for i,j in enumerate(groups):
  t=(x[j]-x[j[0]])/(x[j[-1]]-x[j[0]]);M=np.c_[1-t,t];B=p[j,None]*M;B=B@np.linalg.inv(M.T@B)
  H[j,2*i:2*i+2]=M;A[j,2*i:2*i+2]=B;G.append(B[[0,-1]]);X.extend(x[j[[0,-1]]])
 assert np.max(abs(H.T@A-np.eye(r)))<2e-12 and np.max(abs(H@X-x))<1e-12
 return H,A,np.asarray(G),np.array(X)
def main():
 t0=time.monotonic();g=np.load(P/'GRAPH_fine.npz');cap=np.load(D/'CAPTURE.npz');m=int(g['inner_count']);xx=g['x'];x,y=xx[:m],xx[m:];w=g['wx'];scale=float(g['scale']);ep=float(g['energy_offset_eV']);d0=ep*e/h
 meta=[json.loads((D/f'KNOT_{i}.json').read_text()) for i in [1,64,128]];kn=[dict(np.load(D/f'KNOT_{i}.npz')) for i in [1,64,128]]
 for j,idx in enumerate([1,64,128]):assert meta[j]['raw_sha']==sha(D/f'KNOT_{idx}.npz') and np.array_equal(kn[j]['x'],xx)
 u,xi,T,H,nh,Tr=cap['clock'].T;ts=clock(u,H);nu=kn[0]['nu'];ns=cap['nu'];o=np.argsort(ns);ns=ns[o];occ=cap['occupation'][:,o];act=np.array([np.interp(nu,ns,z*np.exp(h*ns/(k*t))) for z,t in zip(occ,T)])
 Pi=np.array([8*np.pi*d0/c**3*nu*nu*np.exp(-h*nu/(k*t))*w/n for t,n in zip(T,nh)])
 assert np.all(act>0) and np.all(Pi>0)
 neutral=nh*(1-xi);eta=neutral/nh
 base=[q['C']/(m0['nHI']/m0['nH']) for q,m0 in zip(kn,meta)]
 def mat(i,knot_ids):
  ids=np.array(knot_ids);j=int(np.clip(np.searchsorted(ids,i,side='right')-1,0,len(ids)-2));a,b=ids[j:j+2];f=(T[i]-T[a])/(T[b]-T[a]);assert -1e-12<=f<=1+1e-12
  lookup={0:base[0],63:base[1],127:base[2]}
  return eta[i]*((1-f)*lookup[a]+f*lookup[b])
 # Endpoint-only kernel holdout, same true middle source.
 direct=coeff(kn[1]['C'],Pi[63,:m],act[63,m:],x,y);approx=coeff(mat(63,[0,127]),Pi[63,:m],act[63,m:],x,y)
 holdout=[float(np.linalg.norm(a-b)/max(np.linalg.norm(a),1e-300)) for a,b in zip(direct,approx)]
 n0=Pi[0,:m]*act[0,:m]/scale;fullcoeff=[]
 for i in range(128):
  C=mat(i,[0,63,127]);d,b,K,q=coeff(C,Pi[i,:m],act[i,m:],x,y);fullcoeff.append([d,b/scale,K,q/scale])
 def integrate_full(c0):
  v=n0.copy();E=0.;bn=bu=0.;led=[]
  for i in range(1,128):
   dt=ts[i]-ts[i-1];d,b,K,q=c0[i];z=(v+dt*b)/(1+dt*d);assert min(z)>0;f=z-v;Q=dt*(q-K@z);E+=Q;bn-=f.sum();bu+=Q-x@f;v=z;led.append([v.sum(),x@v,bn,bu,E,v.min()])
  return v,np.array(led)
 ref,ledger=integrate_full(fullcoeff);out={'time_s':ts,'N0':n0,'full':ref,'full_ledger':ledger,'Pi':Pi,'activity':act,'source_coeff':np.array([v[1] for v in fullcoeff]),'loss_coeff':np.array([v[0] for v in fullcoeff]),'energy_loss':np.array([v[2] for v in fullcoeff]),'energy_source':np.array([v[3] for v in fullcoeff])}
 # sparse source sampling of actual OUTER activity at fixed real times, preserve positive interpolation
 sparse=[]
 for count in [2,5,17]:
  ids=np.unique(np.rint(np.linspace(0,127,count)).astype(int));aa=np.array([np.interp(ts,ts[ids],act[ids,j]) for j in range(m,len(xx))]).T;co=[]
  for i in range(128):
   C=mat(i,[0,63,127]);d,b,K,q=coeff(C,Pi[i,:m],aa[i],x,y);co.append([d,b/scale,K,q/scale])
  v,l=integrate_full(co);sparse.append(dict(knots=len(ids),indices=ids.tolist(),activity_relative=float(np.linalg.norm(aa-act[:,m:])/np.linalg.norm(act[:,m:])),recoil_eV_H=float(l[-1,4]*ep*scale),relative_recoil=float(abs(l[-1,4]-ledger[-1,4])/max(abs(ledger[-1,4]),1e-300)),stock_L1=float(abs(v-ref).sum())));out[f'sparse{count}_ledger']=l;out[f'sparse{count}_final']=v
 parts=json.loads((PARTS/'PARTITIONS.json').read_text());rows=[]
 for name in ['uniform78','adaptive156','uniform156']:
  groups=[np.array(a) for a in parts[name]['groups'] if a[0]<m]
  H0,A0,G0,X=lift(x,groups,Pi[63,:m]/scale)
  for lane in ['fixed','moving']:
   start=time.monotonic();v=H0.T@n0;v0=v.copy();E=bn=bu=0.;ls=[];nf=0
   for i in range(1,128):
    dt=ts[i]-ts[i-1];d,b,K,q=fullcoeff[i]
    if lane=='moving':
     HH,A,G,X0=lift(x,groups,Pi[i,:m]/scale);assert np.array_equal(HH,H0) and np.array_equal(X0,X)
    else:A,G=A0,G0
    # block-local assembly avoids dense H^T D A multiplication
    M=np.array([H0[j,2*k0:2*k0+2].T@(d[j,None]*A[j,2*k0:2*k0+2]) for k0,j in enumerate(groups)])
    z=solve2(np.eye(2)[None,:,:]+dt*M,(v+dt*(H0.T@b)).reshape(-1,2))
    if not (guard(v,G) and guard(z,G)):
     f=A@v if guard(v,G) else endpoint_lift(v,groups,m);assert np.all(f>=0) and np.max(abs(H0.T@f-v))<1e-12
     a=(f+dt*b)/(1+dt*d);z=H0.T@a;Q=dt*(q-K@a);nf+=1
    else:Q=dt*(q-(K@A)@z)
    f=z-v;bn-=f.sum();bu+=Q-X@f;E+=Q;v=z;ls.append([v.sum(),X@v,bn,bu,E,v.min()])
   ls=np.array(ls);nr=float(np.max(abs(ls[:,0]+ls[:,2]-v0.sum())));er=float(np.max(abs(ls[:,1]+ls[:,3]-X@v0-ls[:,4])))
   assert nr<1e-10*max(v0.sum(),1.) and er<1e-9*max(1.,abs(E))
   rows.append(dict(name=name,lane=lane,states=len(v),fallback=nf,recoil_eV_H=float(E*ep*scale),relative_recoil=float(abs(E-ledger[-1,4])/max(abs(ledger[-1,4]),1e-300)),moment_L1=float(abs(v-H0.T@ref).sum()),number_defect=nr,energy_defect=er,seconds=time.monotonic()-start));out[f'{name}_{lane}_ledger']=ls;out[f'{name}_{lane}_final']=v;out[name+'_H']=H0;out[name+'_X']=X
   print(name,lane,rows[-1],flush=True)
 np.savez_compressed(D/'HISTORY.npz',**out);put(D/'RESULT.json',dict(scope='actual 128 outgoing source endpoint spectra from C4AL replay; 127 actual time intervals, fixed physical frequency and cross-only prescribed exterior; 3 exact conductance knots with linear normalized kernel interpolation; no self-consistent return or expansion in cross lane',capture_sha=sha(D/'CAPTURE.npz'),knots=meta,clock_seconds=float(ts[-1]),full_recoil=float(ledger[-1,4]*ep*scale),kernel_holdout_relative=holdout,sparse=sparse,rows=rows,raw_sha=sha(D/'HISTORY.npz'),seconds=time.monotonic()-t0))
if __name__=='__main__':main()
