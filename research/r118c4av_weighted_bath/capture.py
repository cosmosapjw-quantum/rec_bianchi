"""Observational replay capture on accepted endpoints1409--1536, with full-prefix byte checks."""
from pathlib import Path
import hashlib,sys,json,time
import numpy as np
D=Path(__file__).resolve().parent;AT=D.parent/'r118c4at_source_holdout';P=D.parent/'r118c4al_geometric_owner';p=P/'center.py'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
frozen=sha(AT/'FROZEN_TRAINING.json');baseline=json.loads((AT/'BASELINE.json').read_text());assert sha(p)==baseline['source_hashes']['research/r118c4al_geometric_owner/center.py']
s=p.read_text();a='y=np.zeros(len(x));ys=[y.copy()]';assert s.count(a)==1;s=s.replace(a,'capture_rows=[];capture_rays=[];capture_occ=[];capture_u=[];y=np.zeros(len(x));ys=[y.copy()]')
a='A[i-1]=cof;limits.extend';assert s.count(a)==1
s=s.replace(a,'''if 1409<=i<=1536:
   dep=np.sum(cof[:,:311,:],axis=-1);_,wr=m.state(r);wr=wr/wr.sum();occ=dep+fr[None,:]
   assert occ.shape==(ctx.nr,311) and np.all(occ>0) and np.all(wr>0)
   capture_rows.append([r,xx,tt*3000,H(r),nh0*np.exp(-3*r),Tr0*np.exp(-r)])
   capture_rays.append(occ);capture_occ.append(wr@occ);capture_u.append(wr)
  A[i-1]=cof;limits.extend''')
a="np.savez_compressed(D/(name+'.npz'),";assert s.count(a)==1
s=s.replace(a,"np.savez_compressed(OUT/'REPLAY.npz',").replace("(D/(name+'.json')).write_text","(OUT/'REPLAY.json').write_text")
a="assert thermal=='fixed'\n np.savez_compressed(OUT/'REPLAY.npz',";assert s.count(a)==1
s=s.replace(a,"""assert thermal=='fixed'
 np.savez_compressed(OUT/'CAPTURE.npz',clock=np.asarray(capture_rows),nu=nu,occupation=np.asarray(capture_occ),rays=np.asarray(capture_rays),weights=np.asarray(capture_u),source_scale=scale)
 np.savez_compressed(OUT/'REPLAY.npz',""")
s=s[:s.index("if __name__=='__main__':run(")]
ns={'__file__':str(p),'__name__':'capture_late_replay','OUT':D};exec(compile(s,str(p)+'::late_capture','exec'),ns)
ns['run']('center_match_geo',16,1536,'event_joint','fixed',1)
a=np.load(D/'REPLAY.npz');b=np.load(P/'center_match_geo_event_joint_16_1773_fixed_s1.npz');z=np.load(D/'CAPTURE.npz')
assert len(z['clock'])==128 and np.array_equal(a['u'],b['u'][:1537]) and np.array_equal(z['clock'][:,0],a['u'][1409:1537])
keys=['gas_x','gas_T','dy','ledger','source','center'];parity={k:(a[k].dtype.str==b[k].dtype.str and a[k].shape==b[k][:len(a[k])].shape and a[k].tobytes(order='C')==b[k][:len(a[k])].tobytes(order='C')) for k in keys};assert all(parity.values()),parity
assert np.all(z['occupation']>0) and np.max(abs(np.einsum('tr,trf->tf',z['weights'],z['rays'])-z['occupation']))<1e-20
assert sha(AT/'FROZEN_TRAINING.json')==frozen
out=dict(scope='actual native C4AL accepted endpoints1409--1536; prescribed original T and geometry; physical outgoing occupancy; no virtual stock substitution',replayed_steps=1536,captured_steps=[1409,1536],source_code_sha=sha(p),archive_sha=sha(P/'center_match_geo_event_joint_16_1773_fixed_s1.npz'),replay_sha=sha(D/'REPLAY.npz'),capture_sha=sha(D/'CAPTURE.npz'),frozen_training_sha=frozen,byte_parity=parity,clock_first=z['clock'][0].tolist(),clock_last=z['clock'][-1].tolist())
(D/'CAPTURE.json').write_text(json.dumps(out,indent=2)+'\n');print('CAPTURE',out,flush=True)
