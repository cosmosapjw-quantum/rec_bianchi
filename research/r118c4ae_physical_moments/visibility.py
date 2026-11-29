"""Actual live HII thermal response on the finite R145 observer.
Reuse byte-verified archived HTT native REC consumer, independent GL32 oracle.
"""
from pathlib import Path
import hashlib,json,tarfile,subprocess as sp,tempfile,sys
import numpy as np
from numpy.polynomial.legendre import leggauss
from scipy.interpolate import CubicSpline
D=Path(__file__).resolve().parent;P=D.parent;R=D.parents[1];H=Path.home();Y=P/'r118c4ac_wing_replacement';Z=P/'r118c4ad_correlated_events';HT=H/'Dropbox/bianchi/htt_base';rev='3dfad4e9cdc87f798ee828cf2714f749c7b9dfdd'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def blob(p):return sp.check_output(['git','-C',str(HT),'show',rev+':'+p])
def main():
 root='docs/research_program/observational_publication_20261015/R145_NATIVE_THREE_OWNER_OBSERVABLE_20261129/'
 j=json.loads(blob(root+'C10_BACKUP.json'));build=json.loads(blob(root+'C5_BUILD.json'));lock=json.loads(blob(root+'INPUT_LOCK.json'));a=j['archive'];arc=Path(a['path']);assert sha(arc)==a['sha256']
 crate=sp.check_output(['git','-C',str(R),'rev-parse','HEAD:rust/rec_microphysics'],text=True).strip();assert crate==lock['producers']['rec']['crate_tree']
 with tarfile.open(arc) as t:
  raw=t.extractfile('binaries/htt_r145_visibility').read()
  assert hashlib.sha256(raw).hexdigest()==build['binaries']['htt_r145_visibility']['sha256']==a['members_sha256']['binaries/htt_r145_visibility']
  src=t.extractfile('repo/scripts/r145/visibility.rs').read();assert src==blob('scripts/r145/visibility.rs')
 (D/'visibility.rs').write_bytes(src)
 sys.path.insert(0,str(P/'r118c4w_constraint_h'));from finite_h import context
 c=context(128);geo=P/'r118c4z_spectral_split/JOINED.npz';g=np.load(geo);u=g['u'];Hf=CubicSpline(u,np.log(g['base_h']*2.1842852410855023e-18));gl,gw=leggauss(32)
 rows=[];arr={}
 with tempfile.TemporaryDirectory(prefix='r118c4ae_visibility_') as tmp:
  exe=Path(tmp)/'visibility';exe.write_bytes(raw);exe.chmod(0o700)
  def native(t,nh,x,dx):
   q=Path(tmp)/'input.tsv';np.savetxt(q,np.c_[t,nh,x,dx],fmt='%.17e')
   p=sp.run([str(exe),str(q)],capture_output=True,text=True,check=True,timeout=30)
   cs=float(p.stderr.strip().split('C_SIGMA_T_M3_S=')[-1]);return np.loadtxt(p.stdout.splitlines()[1:]),cs
  for n,ep in [(8,.01),(8,.001),(16,.001)]:
   base=np.load(Z/f'r1_n{n}.npz');lo=Y/f'r{1-ep:g}_n{n}.npz';hi=Y/f'r{1+ep:g}_n{n}.npz';l=np.load(lo);r=np.load(hi);clock=base['u'];assert np.array_equal(clock,l['u']) and np.array_equal(clock,r['u'])
   q=(clock[:-1]+clock[1:])[:,None]/2+np.diff(clock)[:,None]*gl/2
   dt=np.diff(clock)/2*(np.exp(-Hf(q))@gw);t=np.r_[0.,np.cumsum(dt)];nh=np.array([c.model.cosmology(np.expm1(-v))[1] for v in clock]);x=base['y'][:,0];xl=l['y'][:,0];xr=r['y'][:,0];dx=(xr-xl)/(2*ep)
   out,cs=native(t,nh,x,dx);nl,_=native(t,nh,xl,np.zeros_like(x));nr,_=native(t,nh,xr,np.zeros_like(x))
   # exact integrand of native log-linear density and linear yield, NOT trapezoid.
   w=(gl+1)/2;rho=nh[:-1,None]*np.exp(w*np.log(nh[1:]/nh[:-1])[:,None]);quad=lambda v:cs*np.diff(t)*((rho*(v[:-1,None]*(1-w)+v[1:,None]*w))@(gw/2))
   tau=quad(x);dta=quad(dx);near=np.r_[np.cumsum(tau[:0:-1])[::-1],0.];dn=np.r_[np.cumsum(dta[:0:-1])[::-1],0.]
   mass=np.exp(-near)*-np.expm1(-tau);dm=np.exp(-near-tau)*dta-mass*dn
   ref=np.c_[tau,near,near+tau,mass,dta,dn,dn+dta,dm]
   scale=np.maximum(np.max(abs(ref),axis=0),1e-300);err=np.max(abs(ref-out),axis=0)/scale
   fd=(nr[:,:4]-nl[:,:4])/(2*ep);fderr=float(np.linalg.norm(fd[:,3]-dm)/np.linalg.norm(dm))
   survival=np.exp(-out[0,2]);survival_j=-survival*out[0,6]
   bud=abs(out[:,3].sum()+survival-1.);dbud=abs(out[:,7].sum()+survival_j)
   assert max(err)<2e-11 and bud<1e-13 and dbud<1e-13
   row=dict(nsub=n,epsilon=ep,steps=len(t)-1,proper_seconds=float(t[-1]),optical_depth=float(out[0,2]),visibility_mass=float(out[:,3].sum()),visibility_response=float(out[:,7].sum()),survival_response=float(survival_j),oracle_scaled_max=float(max(err)),fd_mass_relative=fderr,number_budget=bud,tangent_budget=dbud,lo_sha=sha(lo),hi_sha=sha(hi))
   rows.append(row);tag=f'{n}_{ep:g}';arr[tag+'_input']=np.c_[t,nh,x,dx];arr[tag+'_native']=out;arr[tag+'_oracle']=ref;arr[tag+'_fd']=fd;print(row,flush=True)
 (D/'VISIBILITY.json').write_text(json.dumps(dict(rows=rows,htt_commit=rev,archive_sha=a['sha256'],native_binary_sha=hashlib.sha256(raw).hexdigest(),crate_tree=crate,source_sha=sha(D/'visibility.rs'),geometry_sha=sha(geo),scope='actual 128-step controlled thermal history, comoving normal proper-time finite observer, HII-only yield, native log-linear density, finite live dHII input; not CMB visibility peak'),indent=2)+'\n');np.savez_compressed(D/'VISIBILITY.npz',**arr)
if __name__=='__main__':main()
