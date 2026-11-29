"""R147 depth/shape decomposition using actual REC live HII response and R145 native consumer."""
from pathlib import Path
import ast,json,hashlib,subprocess as sp,tarfile,tempfile
import numpy as np
from numpy.polynomial.legendre import leggauss
D=Path(__file__).resolve().parent;Y=D.parent/'r118c4ae_physical_moments';H=Path.home();HT=H/'Dropbox/bianchi/htt_base'
rev='84bd41ee81d6fc8882a1b91ca381ef3d187c41fc';r145='3dfad4e9cdc87f798ee828cf2714f749c7b9dfdd'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def blob(rev,p):return sp.check_output(['git','-C',str(HT),'show',rev+':'+p])
def main():
 src=blob(rev,'scripts/r147/common.py');p=D/'r147_common.py';p.write_bytes(src)
 code=ast.parse(src.decode());f=ast.Module(body=[n for n in code.body if isinstance(n,ast.FunctionDef) and n.name in ['weights','template','project']],type_ignores=[]);ast.fix_missing_locations(f)
 ns={'np':np,'leggauss':leggauss,'CS':1.994356946945426e-20};exec(compile(f,str(p),'exec'),ns)
 z=np.load(Y/'VISIBILITY.npz');j=json.loads((Y/'VISIBILITY.json').read_text());root='docs/research_program/observational_publication_20261015/R145_NATIVE_THREE_OWNER_OBSERVABLE_20261129/'
 a=json.loads(blob(r145,root+'C10_BACKUP.json'))['archive'];arc=Path(a['path']);assert sha(arc)==a['sha256']==j['archive_sha']
 with tarfile.open(arc) as t:raw=t.extractfile('binaries/htt_r145_visibility').read()
 assert hashlib.sha256(raw).hexdigest()==j['native_binary_sha']
 rows=[];arr={}
 with tempfile.TemporaryDirectory(prefix='c4af_visibility_') as td:
  exe=Path(td)/'visibility';exe.write_bytes(raw);exe.chmod(0o700)
  def native(t,n,x,dx):
   f=Path(td)/'input.tsv';np.savetxt(f,np.c_[t,n,x,dx],fmt='%.17e');r=sp.run([str(exe),str(f)],capture_output=True,text=True,check=True,timeout=30)
   return np.loadtxt(r.stdout.splitlines()[1:]),float(r.stderr.strip().split('C_SIGMA_T_M3_S=')[-1])
  for r in j['rows']:
   nsub,eps=r['nsub'],r['epsilon'];tag=f'{nsub}_{eps:g}';t,n,x,d=z[tag+'_input'].T;native0,cs=native(t,n,x,d);assert np.array_equal(native0,z[tag+'_native'])
   q=ns['weights'](t,n,cs)
   # Actual clock recovered from density n_H~a^-3, exact same finite interval; normalized eta.
   u=-np.log(n/n[0])/3;eta=u+np.log(1601)-np.log(1111) # additive origin arbitrary only with matching window
   zw=np.exp(np.log(1601)-eta)-1;window=[float(zw.min()),float(zw.max())]
   de,ds=ns['project'](eta,d,q,window)
   assert np.linalg.norm(de+ds-d)<1e-12*np.linalg.norm(d)
   u1,_=native(t,n,x,de);v1,_=native(t,n,x,ds)
   err=float(np.linalg.norm(u1[:,4:]+v1[:,4:]-native0[:,4:])/max(np.linalg.norm(native0[:,4:]),1e-300));assert err<1e-12
   tau_err=float(abs(q@ds));assert tau_err<1e-12*max(float(q@abs(d)),1e-300)
   # Finite shape pair at fixed total optical depth; native actual shape derivative remains nonzero cellwise.
   a1,_=native(t,n,x+eps*ds,np.zeros_like(d));a0,_=native(t,n,x-eps*ds,np.zeros_like(d));assert np.min(x-eps*abs(ds))>0
   shape=(a1[:,3]-a0[:,3])/(2*eps);rel=float(np.linalg.norm(shape-v1[:,7])/np.linalg.norm(v1[:,7]))
   out=dict(nsub=nsub,epsilon=eps,optical_depth=float(native0[0,2]),depth_direction_tau=float(q@de),shape_direction_tau=float(q@ds),native_shape_tau=float(v1[0,6]),full_mass_derivative=float(native0[:,7].sum()),depth_mass_derivative=float(u1[:,7].sum()),shape_mass_derivative=float(v1[:,7].sum()),shape_L1=float(np.sum(abs(v1[:,7]))),shape_l2=float(np.linalg.norm(v1[:,7])),full_l2=float(np.linalg.norm(native0[:,7])),analytic_additive_relative=err,finite_shape_depth_defect=float(max(abs(a0[0,2]-native0[0,2]),abs(a1[0,2]-native0[0,2]))),finite_shape_response_relative=rel)
   assert out['finite_shape_depth_defect']<1e-14 and abs(out['shape_mass_derivative'])<1e-13 and rel<1e-5
   rows.append(out);arr[tag+'_weights']=q;arr[tag+'_d']=d;arr[tag+'_depth']=de;arr[tag+'_shape']=ds;arr[tag+'_native_full']=native0;arr[tag+'_native_depth']=u1;arr[tag+'_native_shape']=v1;arr[tag+'_shape_fd']=shape
   print(out,flush=True)
 (D/'DEPTH_SHAPE.json').write_text(json.dumps(dict(rows=rows,r147_commit=rev,r147_source_sha=sha(p),r145_binary_sha=j['native_binary_sha'],visibility_sha=sha(Y/'VISIBILITY.npz'),scope='actual finite H-only thermal response on fixed proper clock, R147 exact depth projection with chosen smooth window spanning actual history, R145 native visibility; not full retarded analytic atomic tangent or CMB sky'),indent=2)+'\n')
 np.savez_compressed(D/'DEPTH_SHAPE.npz',**arr)
if __name__=='__main__':main()
