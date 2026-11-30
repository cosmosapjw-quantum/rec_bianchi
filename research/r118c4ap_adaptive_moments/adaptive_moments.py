"""Actual positive physical COM graph: frozen adaptive moment evolution, not an accelerated solver."""
import numpy as np,math,json,hashlib,time,sys
from scipy.optimize import brentq,root
from scipy.special import logsumexp
from pathlib import Path
D=Path(__file__).resolve().parent;P=D.parent/'r118c4ao_event_nodes'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,o):p.write_text(json.dumps(o,indent=2,allow_nan=False)+'\n')
def entropy(x,p,n,d):
 if len(x)<=d+1:return n.copy()
 m=math.fsum(n);assert m>0;u=(x-x[0])/(x[-1]-x[0]);V=np.stack([u**k for k in range(1,d+1)],axis=1);lp=np.log(p);target=n@V/m
 def calc(b):
  h=lp+V@b;w=np.exp(h-logsumexp(h));v=w@V;cov=(V-v).T@(w[:,None]*(V-v));return w,v-target,cov
 if d==1:
  b=np.array([brentq(lambda l:calc(np.array([l]))[1][0],-1e5,1e5,xtol=1e-12)])
 else:
  a=root(lambda b:calc(b)[1],np.zeros(d),jac=lambda b:calc(b)[2],tol=1e-10);b=a.x
 w,err,_=calc(b);assert np.max(abs(err))<2e-11 and np.all(w>0),(d,err,b)
 return m*w
def reconstruct(x,p,n,groups,degree):
 out=np.empty_like(n)
 for j in groups:out[j]=entropy(x[j],p[j],n[j],degree)
 assert np.all(out>0)
 return out
def split_partition(groups,i):
 j=groups[i];assert len(j)>=4
 k=len(j)//2;return groups[:i]+[j[:k],j[k:]]+groups[i+1:]
def flux(C,p,n,m):
 a=n[:m]/p[:m];b=n[m:]/p[m:];f=C*(b[None,:]-a[:,None]);return np.r_[f.sum(1),-f.sum(0)],f
def metrics(x,C,p,n,z,m):
 f,F=flux(C,p,n,m);g,G=flux(C,p,z,m);dx=x[:m,None]-x[None,m:];gn=np.sum(abs(F));ge=np.sum(abs(dx*F))
 return dict(number_flux_error=float(abs(G.sum()-F.sum())/max(gn,1e-300)),energy_flux_error=float(abs(np.sum(dx*(G-F)))/max(ge,1e-300)),action_L1=float(np.sum(abs(f-g))/max(np.sum(abs(f)),1e-300)),stock_L1=float(np.sum(abs(n-z))/np.sum(n)),number_flux=float(F.sum()),energy_flux_x=float(np.sum(dx*F)))
def train(x,C,p,states,base,m,count,adaptive):
 groups=base.copy()
 while len(groups)<count:
  if adaptive:
   score=np.zeros(len(groups))
   for n in states:
    z=reconstruct(x,p,n,groups,1);f,F=flux(C,p,n,m);g,G=flux(C,p,z,m)
    # local incident action discrepancy, plus absolute weighted energy flux; normalized by global norms.
    d=np.abs(f-g);v=np.abs(F-G)*np.abs(x[:m,None]-x[None,m:]);ev=np.r_[v.sum(1),v.sum(0)]
    score+=np.array([d[j].sum()/max(np.sum(abs(f)),1e-300)+ev[j].sum()/max(np.sum(abs(F)*abs(x[:m,None]-x[None,m:])),1e-300) for j in groups])
  else:score=np.array([len(j) for j in groups],float)
  score[np.array([len(j)<4 for j in groups])]=-np.inf;i=int(np.argmax(score));assert np.isfinite(score[i]);groups=split_partition(groups,i)
 return groups
def evolve(x,C,p,N,m,groups,degree,steps,T):
 n=N.copy();dt=T/steps;ledger=[];mat=0.;N0=math.fsum(n);E0=math.fsum(x*n)
 if groups is not None:n=reconstruct(x,p,n,groups,degree)
 for i in range(steps):
  f,F=flux(C,p,n,m);q=n+dt*f
  assert min(q)>0
  mat-=dt*math.fsum(x*f);q0=q.copy()
  if groups is not None:q=reconstruct(x,p,q,groups,degree)
  assert abs(math.fsum(q)-math.fsum(q0))<2e-12*N0 and abs(math.fsum(x*(q-q0)))<2e-10*N0
  n=q;ledger.append([math.fsum(n)-N0,math.fsum(x*n)-E0+mat,mat,min(n)])
 l=np.asarray(ledger);assert np.max(abs(l[:,0]))<2e-10*N0 and np.max(abs(l[:,1]))<2e-9*N0
 return n,l
def main():
 t=time.monotonic();q=P/'GRAPH_fine.npz';raw=np.load(q);x=raw['x'];C=raw['C'];p=raw['Pi'];N=raw['N0'];n8=raw['N8'];hold=raw['N32'];m=int(raw['inner_count']);scale=float(raw['scale']);ep=float(raw['energy_offset_eV']);p=p/scale;C=C/scale;N=N/scale;n8=n8/scale;hold=hold/scale
 base=[np.flatnonzero(raw['groups']==g) for g in np.unique(raw['groups'])]
 assert np.array_equal(np.sort(np.concatenate(base)),np.arange(len(x))) and all(np.all(j<m) or np.all(j>=m) for j in base)
 d=np.r_[C.sum(1),C.sum(0)]/p;T=10/max(d)
 parts={'base39':(base,1),'base39_degree2':(base,2)}
 for count in [78,156]:
  for label,ad in [('uniform',False),('adaptive',True)]:
   t0=time.monotonic();gs=train(x,C,p,[N,n8],base,m,count,ad);parts[f'{label}{count}']=(gs,1);print('partition',label,count,time.monotonic()-t0,flush=True)
 part={k:dict(degree=d,groups=[j.tolist() for j in gs]) for k,(gs,d) in parts.items()};write(D/'PARTITIONS.json',part)
 results={};out={};refs={}
 for steps in [16,32,64]:
  refs[steps],out[f'full_{steps}_ledger']=evolve(x,C,p,N,m,None,0,steps,T);out[f'full_{steps}']=refs[steps]
 for k,(gs,d) in parts.items():
  st=time.monotonic();static={}
  for label,n in [('initial',N),('train8',n8),('heldout32',hold)]:
   z=reconstruct(x,p,n,gs,d);out[k+'_'+label]=z;static[label]=metrics(x,C,p,n,z,m)
  hist=[]
  for steps in [16,32,64]:
   v,l=evolve(x,C,p,N,m,gs,d,steps,T);out[f'{k}_{steps}']=v;out[f'{k}_{steps}_ledger']=l;ref=refs[steps]
   hist.append(dict(steps=steps,stock_L1=float(np.sum(abs(v-ref))),energy_error_eV_H=float(abs(math.fsum(x*(v-ref)))*ep*scale),matter_energy_eV_H=float(l[-1,2]*ep*scale),number_defect=float(np.max(abs(l[:,0]))),energy_defect=float(np.max(abs(l[:,1]))),min_stock=float(l[:,3].min()*scale)))
  results[k]=dict(groups=len(gs),degree=d,static=static,dynamics=hist,seconds=time.monotonic()-st);print(k,hist[-1],flush=True)
 np.savez_compressed(D/'MOMENTS.npz',**out);write(D/'RESULT.json',dict(scope='frozen C4AO physical cross-only graph; partition learned on initial and N8, heldout N32; explicit positive moment-projected evolution vs same explicit full graph; no reduced-compute claim',source_sha=sha(q),partition_sha=sha(D/'PARTITIONS.json'),raw_sha=sha(D/'MOMENTS.npz'),T_seconds=T,nodes=len(x),results=results,seconds=time.monotonic()-t))
if __name__=='__main__':main()
