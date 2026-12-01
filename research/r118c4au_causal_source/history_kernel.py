"""Direct source-owned COM conductance on fixed physical frequency chart at selected actual replay epochs."""
from pathlib import Path
import numpy as np,math,json,hashlib,time,sys,concurrent.futures
from scipy.constants import h,k,c,e
D=Path(__file__).resolve().parent;Y=D.parent/'r118c4at_source_holdout';P=D.parent/'r118c4ao_event_nodes';sys.path.insert(0,str(D.parent/'r118c4am_cross_measure'));import cross_measure as cm
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def job(bounds):
 a,b=bounds;C=np.empty((b-a,len(y)));rat=d0/cm.PCC.dnu
 for i in range(a,b,4):
  sl=slice(i,min(i+4,b));nt=np.repeat(x[sl]*rat,len(y));ns=np.tile(y*rat,len(x[sl]));v=np.zeros(len(nt))
  for j in range(0,len(mu),16):v+=aw[j:j+16]@cm.density(nt[None,:],ns[None,:],mu[j:j+16,None])
  C[i-a:sl.stop-a]=v.reshape(len(x[sl]),len(y))*wx[sl,None]*wy[None,:]*rat**2/nh
 assert np.all(C>=0) and np.isfinite(C).all()
 return a,C
def main(index):
 global x,y,wx,wy,d0,nh,mu,aw
 t=time.monotonic();g=np.load(P/'GRAPH_fine.npz');m=int(g['inner_count']);xx=g['x'];x,y=xx[:m],xx[m:];w=g['wx'];wx,wy=w[:m],w[m:];d0=float(g['energy_offset_eV'])*e/h
 z=np.load(Y/'CAPTURE.npz');u,xi,T,H,nh,Tr=z['clock'][index-1];neutral=nh*(1-xi);cm.set_state(T,neutral);PCC=cm.PCC;nu=PCC.nu_abs+d0*xx
 ns=z['nu'];o=np.argsort(ns);ns=ns[o];occ=z['occupation'][index-1,o];assert np.all(occ>0) and np.all(np.diff(ns)>0) and ns.min()<nu.min()<nu.max()<ns.max()
 activity=np.interp(nu,ns,occ*np.exp(h*ns/(k*T)));Pi=8*np.pi*d0/c**3*nu*nu*np.exp(-h*nu/(k*T))*w/nh
 mu,aw=cm.angular(cm.EX.LANES['reference']);C=np.empty((m,len(y)));jobs=[(a,min(a+16,m)) for a in range(0,m,16)]
 with concurrent.futures.ProcessPoolExecutor(max_workers=1) as pool:
  for i,(a,q) in enumerate(pool.map(job,jobs)):
   C[a:a+len(q)]=q
   if (i+1)%16==0:print(index,'blocks',i+1,'wall',time.monotonic()-t,flush=True)
 F=C*(activity[m:][None,:]-activity[:m,None]);out=D/f'KNOT_{index}.npz';np.savez_compressed(out,C=C,Pi=Pi,activity=activity,nu=nu,x=xx,N=Pi*activity)
 (D/f'KNOT_{index}.json').write_text(json.dumps(dict(index=index,u=float(u),xHII=float(xi),T=float(T),H=float(H),nH=float(nh),nHI=float(neutral),Tr=float(Tr),capture_sha=sha(Y/'CAPTURE.npz'),raw_sha=sha(out),elapsed=time.monotonic()-t,direct_number=float(F.sum()),direct_energy_eV_H_s=float(np.sum((x[:,None]-y[None,:])*F)*h*d0/e)),indent=2)+'\n')
 print('COMPLETE',index,flush=True)
if __name__=='__main__':main(int(sys.argv[1]))
