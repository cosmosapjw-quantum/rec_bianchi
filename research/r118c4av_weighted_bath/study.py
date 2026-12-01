"""New disjoint actual owner capture. Only fixed prior goal weights used for acquisition."""
from pathlib import Path
import numpy as np,math,json,hashlib,time,sys
from scipy.constants import h,k,c,e
from weighted import select
D=Path(__file__).resolve().parent;P=D.parent/'r118c4ao_event_nodes';AU=D.parent/'r118c4au_causal_source'
sys.path.insert(0,str(D.parent/'r118c4ar_driven_reduction'));from driven import clock
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def put(p,v):p.write_text(json.dumps(v,indent=2,allow_nan=False)+'\n')
def main():
 start=time.monotonic();g=np.load(P/'GRAPH_fine.npz');cap=np.load(D/'CAPTURE.npz')
 capmeta=json.loads((D/'CAPTURE.json').read_text());assert capmeta['capture_sha']==sha(D/'CAPTURE.npz') and capmeta['captured_steps']==[1409,1536] and all(capmeta['byte_parity'].values())
 bind=json.loads((D/'FROZEN_WEIGHTS.json').read_text());assert bind['weights_sha']==sha(D/'FROZEN_WEIGHTS.npz') and bind['source_sha']==sha(AU/'STUDY.npz')
 wgoal=np.load(D/'FROZEN_WEIGHTS.npz')['w'];w=np.load(P/'GRAPH_fine.npz')['wx'];m=int(g['inner_count']);xx=g['x'];x=xx[:m];y=xx[m:];dx=x[:,None]-y[None,:]
 scale=float(g['scale']);ep=float(g['energy_offset_eV']);d0=ep*e/h
 u,xi,T,H,nh,Tr=cap['clock'].T;ts=clock(u,H);dt=np.r_[0,np.diff(ts)];eta=1-xi;n=len(ts);assert n==128
 knots=[0,63,127];C={};meta={}
 for j in knots:
  p=D/f'KNOT_{j+1}.npz';z=np.load(p);b=json.loads(p.with_suffix('.json').read_text());assert b['raw_sha']==sha(p) and b['capture_sha']==sha(D/'CAPTURE.npz') and np.array_equal(z['x'],xx)
  C[j]=z['C']/eta[j];assert (C[j]>=0).all();meta[str(j+1)]=b
 nu=np.load(D/'KNOT_1.npz')['nu'];ns=cap['nu'];o=np.argsort(ns);ns=ns[o];occ=cap['occupation'][:,o]
 activity=np.array([np.interp(nu,ns,a*np.exp(h*ns/(k*t))) for a,t in zip(occ,T)]);a=activity[:,m:]
 Pi=np.array([8*np.pi*d0/c**3*nu**2*np.exp(-h*nu/(k*t))*w/nn for t,nn in zip(T,nh)])
 assert (activity>0).all() and (Pi>0).all() and ns.min()<nu.min()<nu.max()<ns.max()
 n0=Pi[0,:m]*activity[0,:m]/scale
 policies=[];ac=[]
 for count in [5,9,17,33]:
  for label,weight in [('causal_L2',None),('causal_goal',wgoal)]:
   seen=[]
   def get(i):
    assert not seen or i>seen[-1];seen.append(int(i));return a[i].copy()
   ids,v=select(ts,count,get,weight)
   assert ids.tolist()==seen and np.array_equal(v,a[ids])
   cache={i:x.copy() for i,x in zip(seen,v)}
   ids2,v2=select(ts,count,lambda i:cache[i].copy(),weight)
   assert np.array_equal(ids,ids2) and np.array_equal(v,v2)
   ac.append(dict(count=count,policy=label,acquired=seen,callback_replay_identical=True))
   policies.append((count,label,ids,v))
  ids=np.rint(np.linspace(0,n-1,count)).astype(int);policies.append((count,'uniform_index',ids,a[ids]))
 # Reconstruct only after paid selection; exact hidden spectra for scoring only.
 allA=np.stack([a]+[np.array([np.interp(ts,ts[ii],v[:,k]) for k in range(a.shape[1])]).T for _,_,ii,v in policies],axis=1)
 assert allA.shape==(128,13,480) and (allA>0).all()
 put(D/'ACQUISITION.json',dict(scope='chronological selection with known complete clock, spectra paid; offline reconstruction and scoring',rows=ac,frozen_weight_sha=bind['weights_sha']))
 def kernel(temp,neutral,ids):
  q=T[ids];j=int(np.clip(np.searchsorted(-q,-temp)-1,0,len(ids)-2));l,r=ids[j:j+2];f=(temp-T[l])/(T[r]-T[l]);assert -1e-12<=f<=1+1e-12
  return neutral*((1-f)*C[l]+f*C[r])
 out=[];raw=dict(time_s=ts,activity=activity,Pi=Pi,N0=n0)
 for ids in [[0,127],knots]:
  v=np.repeat(n0[:,None],13,axis=1);E=np.zeros(13);bn=E.copy();bu=E.copy();led=[];invs=[];Ks=[];qs=[]
  for i in range(1,n):
   mat=kernel(T[i],eta[i],ids);loss=mat.sum(1)/Pi[i,:m];K=(mat*dx).sum(1)/Pi[i,:m];qr=(mat*dx).sum(0);inv=1/(1+dt[i]*loss);A=allA[i]
   nxt=(v+dt[i]*(mat@A.T)/scale)*inv[:,None];assert (nxt>0).all()
   dv=nxt-v;dE=dt[i]*(qr@A.T/scale-K@nxt);E+=dE;bn-=dv.sum(0);bu+=dE-x@dv;v=nxt
   led.append(np.stack([v.sum(0),x@v,bn,bu,E,v.min(0)],axis=1));invs.append(inv);Ks.append(K);qs.append(qr)
  led=np.array(led);nd=float(np.max(abs(led[:,:,0]+led[:,:,2]-n0.sum())));ed=float(np.max(abs(led[:,:,1]+led[:,:,3]-x@n0-led[:,:,4])));assert nd<1e-12 and ed<1e-11,(nd,ed)
  lam=np.zeros(m);omega=np.zeros_like(a)
  for i in range(n-1,0,-1):
   j=i-1;lam=-dt[i]*Ks[j]+(invs[j+1]*lam if i<n-1 else 0)
   omega[i]=dt[i]*(qs[j]+(invs[j]*lam)@kernel(T[i],eta[i],ids))/scale
  ref=float(E[0]*ep*scale);rows=[]
  for j,(count,label,ix,_) in enumerate(policies,1):
   diff=float((E[j]-E[0])*ep*scale);con=np.sum(omega*(allA[:,j]-a),axis=1)*ep*scale;pred=math.fsum(con)
   assert abs(diff-pred)<1e-18
   rows.append(dict(count=count,policy=label,indices=ix.tolist(),error_eV_H=diff,relative_error=abs(diff)/abs(ref),goal_envelope=math.fsum(abs(con)),adjoint_defect=diff-pred,stock_L1_scaled=float(abs(v[:,j]-v[:,0]).sum())))
  tag='kernel'+str(len(ids));raw[tag+'_ledger']=led;raw[tag+'_final']=v;raw[tag+'_omega']=omega
  out.append(dict(kernel_knots=[j+1 for j in ids],reference_eV_H=ref,number_defect=nd,energy_defect=ed,rows=rows))
 # independent dense source temporal refinement on same physical clock and interpolants
 temporal=[]
 for sub in [1,2,4]:
  v=n0.copy();J=0.;led=[]
  for i in range(1,n):
   d=dt[i]/sub
   for j in range(1,sub+1):
    f=j/sub;t=(1-f)*T[i-1]+f*T[i];neutral=(1-f)*eta[i-1]+f*eta[i];nn=(1-f)*nh[i-1]+f*nh[i];A=(1-f)*a[i-1]+f*a[i]
    mat=kernel(t,neutral,knots);p=8*np.pi*d0/c**3*nu[:m]**2*np.exp(-h*nu[:m]/(k*t))*w[:m]/nn
    loss=mat.sum(1)/p;K=(mat*dx).sum(1)/p;qr=(mat*dx).sum(0);v=(v+d*(mat@A)/scale)/(1+d*loss)
    J+=d*(qr@A/scale-K@v)
  temporal.append(dict(sub=sub,recoil_eV_H=float(J*ep*scale),positive=bool((v>0).all())))
 assert abs(temporal[0]['recoil_eV_H']-out[1]['reference_eV_H'])<1e-18
 gap=abs(out[1]['reference_eV_H']-out[0]['reference_eV_H'])/abs(out[1]['reference_eV_H'])
 old=abs(np.load(AU/'STUDY.npz')['kernel5_omega']).sum(0);new=abs(raw['kernel3_omega']).sum(0);cos=float(old@new/(np.linalg.norm(old)*np.linalg.norm(new)))
 np.savez_compressed(D/'STUDY.npz',**raw)
 put(D/'RESULT.json',dict(scope='new actual late source window1409–1536, conditional prescribed cross-only bath; no native feedback',rows=out,temporal=temporal,kernel_2to3_relative=gap,prior_new_weight_cosine=cos,capture_sha=sha(D/'CAPTURE.npz'),frozen_weights_sha=bind['weights_sha'],kernels=meta,raw_sha=sha(D/'STUDY.npz'),seconds=time.monotonic()-start))
 print('RESULT',gap,cos,[(r['count'],r['policy'],r['relative_error']) for r in out[-1]['rows']],flush=True)
if __name__=='__main__':main()
