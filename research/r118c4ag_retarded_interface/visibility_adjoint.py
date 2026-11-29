"""Exact reverse-mode of the actual finite visibility recurrence, fixed depth.
Independent GL32 interval weights and actual R145 native JVP/finite shape pairs.
"""
from pathlib import Path
import numpy as np,json,hashlib,subprocess as sp,tarfile,tempfile
from numpy.polynomial.legendre import leggauss
D=Path(__file__).resolve().parent;Y=D.parent/'r118c4af_coarse_form';Z=D.parent/'r118c4ae_physical_moments';H=Path.home();HT=H/'Dropbox/bianchi/htt_base'
REV='5ced0d970c224cbeb2ba6c566c8dc1d763980a2e';R145='3dfad4e9cdc87f798ee828cf2714f749c7b9dfdd'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def blob(rev,p):return sp.check_output(['git','-C',str(HT),'show',rev+':'+p])
def main():
 src=blob(REV,'scripts/r147/common.py');assert src==(Y/'r147_common.py').read_bytes()
 v=np.load(Z/'VISIBILITY.npz');d=np.load(Y/'DEPTH_SHAPE.npz');j=json.loads((Y/'DEPTH_SHAPE.json').read_text());r0=json.loads((Z/'VISIBILITY.json').read_text())
 root='docs/research_program/observational_publication_20261015/R145_NATIVE_THREE_OWNER_OBSERVABLE_20261129/';a=json.loads(blob(R145,root+'C10_BACKUP.json'))['archive'];arc=Path(a['path']);assert sha(arc)==a['sha256']==r0['archive_sha']
 with tarfile.open(arc) as ar:raw=ar.extractfile('binaries/htt_r145_visibility').read()
 assert hashlib.sha256(raw).hexdigest()==r0['native_binary_sha']
 gl,gw=leggauss(32);u=(gl+1)/2;w=gw/2;rows=[];arr={}
 with tempfile.TemporaryDirectory(prefix='c4ag_adjoint_') as td:
  exe=Path(td)/'visibility';exe.write_bytes(raw);exe.chmod(0o700)
  def native(t,n,x,dx):
   f=Path(td)/'in.tsv';np.savetxt(f,np.c_[t,n,x,dx],fmt='%.17e');r=sp.run([str(exe),str(f)],capture_output=True,text=True,check=True,timeout=30)
   return np.loadtxt(r.stdout.splitlines()[1:]),float(r.stderr.strip().split('C_SIGMA_T_M3_S=')[-1])
  for r in j['rows']:
   nsub,eps=r['nsub'],r['epsilon'];tag=f'{nsub}_{eps:g}';t,n,x,dx=v[tag+'_input'].T;F,cs=native(t,n,x,dx);assert np.array_equal(F,d[tag+'_native_full'])
   rho=n[:-1,None]*np.exp(np.log(n[1:]/n[:-1])[:,None]*u);lo=cs*np.diff(t)*(rho@(w*(1-u)));hi=cs*np.diff(t)*(rho@(w*u));A=np.zeros((len(t)-1,len(t)));i=np.arange(len(t)-1);A[i,i]=lo;A[i,i+1]=hi;q=A.sum(0)
   assert np.linalg.norm(q-d[tag+'_weights'])/np.linalg.norm(q)<1e-13
   tau=A@x;assert np.max(abs(tau-F[:,0]))<1e-14
   # The primal attenuation is evaluated using stable suffix optical depths.
   z=(t[:-1]+t[1:])/2/t[-1];m=F[:,3];far=F[:,2];shape=d[tag+'_shape'];depth=d[tag+'_depth'];b=depth/(q@depth)
   outshape=d[tag+'_native_shape'];actualfd=d[tag+'_shape_fd']
   for name,g in [('total',np.ones(len(z))),('centroid',z),('quadratic',z*z),('localized',np.exp(-((z-.55)/.15)**2)),('oscillatory',np.cos(3*np.pi*z))]:
    prefix=np.r_[0.,np.cumsum(g*m)[:-1]]
    a0=g*np.exp(-far)-prefix;grad=A.T@a0
    # P=I-b q^T, q^T b=1. Adjoint P^T maps to arbitrary raw directions.
    projected=grad-q*(b@grad)
    jvp=float(g@F[:,7]);adj=float(grad@dx);sh=float(g@outshape[:,7]);sad=float(projected@dx);fd=float(g@actualfd)
    gross=max(float(np.sum(abs(g*F[:,7]))),float(np.sum(abs(grad*dx))),1e-300);sg=max(float(np.sum(abs(g*outshape[:,7]))),float(np.sum(abs(projected*dx))),1e-300)
    e0=abs(jvp-adj)/gross;e1=abs(sh-sad)/sg;e2=abs(sh-fd)/sg
    assert max(e0,e1)<1e-12 and e2<1e-6
    if name=='total':assert np.linalg.norm(projected)/np.linalg.norm(grad)<1e-12
    row=dict(nsub=nsub,epsilon=eps,objective=name,native_jvp=jvp,adjoint=adj,shape_jvp=sh,shape_adjoint=sad,shape_fd=fd,full_gross_error=e0,shape_gross_error=e1,fd_gross_error=e2,gradient_norm=float(np.linalg.norm(grad)),projected_gradient_norm=float(np.linalg.norm(projected)));rows.append(row)
    arr[tag+'_'+name+'_grad']=grad;arr[tag+'_'+name+'_projected']=projected
    print(row,flush=True)
   arr[tag+'_A']=A;arr[tag+'_q']=q;arr[tag+'_b']=b
 (D/'ADJOINT.json').write_text(json.dumps(dict(rows=rows,r147_commit=REV,r147_source_sha=hashlib.sha256(src).hexdigest(),r145_binary_sha=r0['native_binary_sha'],depth_shape_sha=sha(Y/'DEPTH_SHAPE.npz'),visibility_sha=sha(Z/'VISIBILITY.npz'),scope='actual finite fixed-clock observer; linear objective of cell visibility; depth-fixed projected adjoint, not full CMB sky or retarded gas adjoint'),indent=2)+'\n');np.savez_compressed(D/'ADJOINT.npz',**arr)
if __name__=='__main__':main()
