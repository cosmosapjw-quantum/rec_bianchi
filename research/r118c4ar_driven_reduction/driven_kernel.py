"""Fixed physical frequency chart, actual native source snapshots and exact positive COM kernel."""
from pathlib import Path
import numpy as np,math,json,hashlib,time,sys,concurrent.futures
from scipy.constants import h,k,c,e
D=Path(__file__).resolve().parent;R=D.parents[1];P=D.parent/'r118c4ao_event_nodes';sys.path.insert(0,str(D.parent/'r118c4am_cross_measure'));import cross_measure as cm
sys.path.insert(0,str(R/'src'))
from full_bianchi_hyrec.recoil.original_hyrec_physical_flux import parse_original_hyrec_boundary_snapshot_csv
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def put(p,v):p.write_text(json.dumps(v,indent=2,allow_nan=False)+'\n')
def job(bounds):
 a,b=bounds;C=np.empty((b-a,len(y)));rat=d0/cm.PCC.dnu
 for i in range(a,b,4):
  sl=slice(i,min(i+4,b));nt=np.repeat(x[sl]*rat,len(y));ns=np.tile(y*rat,len(x[sl]));v=np.zeros(len(nt))
  for j in range(0,len(mu),16):v+=aw[j:j+16]@cm.density(nt[None,:],ns[None,:],mu[j:j+16,None])
  C[i-a:sl.stop-a]=v.reshape(len(x[sl]),len(y))*wx[sl,None]*wy[None,:]*rat**2/nh
 assert np.all(C>=0) and np.isfinite(C).all()
 return a,C
def main(z):
 global x,y,wx,wy,d0,nh,mu,aw
 t=time.monotonic();g=np.load(P/'GRAPH_fine.npz');m=int(g['inner_count']);xx=g['x'];x,y=xx[:m],xx[m:];w=g['wx'];wx,wy=w[:m],w[m:];d0=float(g['energy_offset_eV'])*e/h
 f=R/'archive/expanded/Full_Bianchi_HyRec_PR04C0C1A_split_domain_boundary_v0_55'/f'pr04c_z{z}.csv'
 s=parse_original_hyrec_boundary_snapshot_csv(f).trajectory;T=s.TM_eV_rescaled*e/k;Tr=s.TR_eV_rescaled*e/k;nh=s.nH_cm3*1e6;neutral=nh*s.x1s
 cm.set_state(T,neutral);PCC=cm.PCC;nu=PCC.nu_abs+d0*xx;ns=s.frequency_Hz;order=np.argsort(ns);ns=ns[order];occ=(s.Dfbar+s.blackbody_occupation)[order];assert np.all(occ>0) and np.all(np.diff(ns)>0) and ns.min()<nu.min()<nu.max()<ns.max()
 activity=np.interp(nu,ns,occ*np.exp(h*ns/(k*T)));Pi=8*np.pi*d0/c**3*nu*nu*np.exp(-h*nu/(k*T))*w/nh;N=Pi*activity;assert np.all(N>0)
 if z==1100:
  C=g['C'];assert np.max(abs(Pi-g['Pi'])/g['Pi'])<1e-12 and np.max(abs(N-g['N0'])/g['N0'])<1e-10
 else:
  mu,aw=cm.angular(cm.EX.LANES['reference']);C=np.empty((m,len(y)));jobs=[(a,min(a+16,m)) for a in range(0,m,16)]
  with concurrent.futures.ProcessPoolExecutor(max_workers=3) as pool:
   for i,(a,q) in enumerate(pool.map(job,jobs)):
    C[a:a+len(q)]=q
    if (i+1)%16==0:print(z,'blocks',i+1,'wall',time.monotonic()-t,flush=True)
 assert np.all(C>=0)
 # precompiled source/loss and exact collision energy row for externally prescribed exterior.
 dx=x[:,None]-y[None,:];d=C.sum(1)/Pi[:m];b=C@activity[m:];H=float(np.sum(dx*C*activity[m:][None,:]));K=np.sum(dx*C,axis=1)/Pi[:m]
 # Direct raw flux check on actual same-snapshot physical stock.
 F=C*(activity[m:][None,:]-activity[:m,None]);q=float(np.sum(dx*F));f0=F.sum(1)
 assert np.max(abs(b-d*N[:m]-f0))<1e-12*max(np.max(abs(C)@activity[m:]),1e-300)
 assert abs((H-K@N[:m])-q)<1e-10*max(np.sum(abs(dx*C*activity[m:][None,:])),1e-300)
 out=D/f'KNOT_{z}.npz';np.savez_compressed(out,C=C,Pi=Pi,N=N,activity=activity,x=xx,nu=nu,d=d,b=b,K=K,H=H)
 put(D/f'KNOT_{z}.json',dict(z=float(s.z),u=-math.log1p(s.z),T=T,Tr=Tr,nHI=neutral,nH=nh,Hubble=float(s.H_s_inv),source_path=str(f),source_sha=sha(f),graph_sha=sha(P/'GRAPH_fine.npz'),raw_sha=sha(out),elapsed=time.monotonic()-t,source_clock='actual archived physical snapshot; fixed physical frequency and positive activity interpolation; no native virtual stock',direct_number=float(f0.sum()),direct_energy_eV_H_s=q*h*d0/e,max_exit=float(d.max()),d0=d0))
 print(z,'complete',time.monotonic()-t,flush=True)
if __name__=='__main__':main(int(sys.argv[1]))
