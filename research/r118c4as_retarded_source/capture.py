"""Replay source-qualified accepted C4AL prefix with only observational capture inserted."""
from pathlib import Path
import hashlib,sys,json,os
D=Path(__file__).resolve().parent;P=D.parent/'r118c4al_geometric_owner';p=P/'center.py'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
s=p.read_text();a='y=np.zeros(len(x));ys=[y.copy()]';assert s.count(a)==1;s=s.replace(a,'capture_rows=[];capture_rays=[];capture_occ=[];capture_u=[];y=np.zeros(len(x));ys=[y.copy()]')
a='A[i-1]=cof;limits.extend';assert s.count(a)==1
s=s.replace(a,'''# Endpoint outgoing physical occupation, not virtual population.
  dep=np.sum(cof[:,:311,:],axis=-1);_,wr=m.state(r);wr=wr/wr.sum();occ=dep+fr[None,:]
  assert occ.shape==(ctx.nr,311) and np.all(occ>0) and np.all(wr>0)
  capture_rows.append([r,xx,tt*3000,H(r),nh0*np.exp(-3*r),Tr0*np.exp(-r)])
  capture_rays.append(occ);capture_occ.append(wr@occ);capture_u.append(wr)
  A[i-1]=cof;limits.extend''')
a="np.savez_compressed(D/(name+'.npz'),";assert s.count(a)==1
s=s.replace(a,"np.savez_compressed(OUT/'REPLAY.npz',").replace("(D/(name+'.json')).write_text","(OUT/'REPLAY.json').write_text")
a="assert thermal=='fixed'\n np.savez_compressed(OUT/'REPLAY.npz',"
assert s.count(a)==1
s=s.replace(a,"""assert thermal=='fixed'
 np.savez_compressed(OUT/'CAPTURE.npz',clock=np.asarray(capture_rows),nu=nu,occupation=np.asarray(capture_occ),rays=np.asarray(capture_rays),weights=np.asarray(capture_u),source_scale=scale)
 np.savez_compressed(OUT/'REPLAY.npz',""")
s=s[:s.index("if __name__=='__main__':run(")]
ns={'__file__':str(p),'__name__':'capture_replay','OUT':D}
exec(compile(s,str(p)+'::capture', 'exec'),ns)
ns['run']('center_match_geo',16,128,'event_joint','fixed',1)
import numpy as np
a=np.load(D/'REPLAY.npz');b=np.load(P/'center_match_geo_event_joint_16_1773_fixed_s1.npz');z=np.load(D/'CAPTURE.npz')
assert len(z['clock'])==128 and np.array_equal(a['u'],b['u'][:129]) and np.array_equal(z['clock'][:,0],a['u'][1:])
d={k:float(np.max(abs(a[k]-b[k][:len(a[k])]))) for k in ['gas_x','gas_T','dy','ledger','source','center']}
# Scope exact same archived trajectory, floating deviations must be small.
assert d['gas_x']<1e-12 and d['gas_T']<1e-9 and d['dy']<1e-8 and d['ledger']<1e-6,d
assert np.all(z['occupation']>0) and np.max(abs(np.einsum('tr,trf->tf',z['weights'],z['rays'])-z['occupation']))<1e-20
(D/'CAPTURE.json').write_text(json.dumps(dict(scope='actual C4AL causal accepted prefix endpoint outgoing physical occupations; captured after native reconstruction, no virtual stock identification; fixed gas T and geometry as original',steps=128,source_code_sha=sha(p),archive_sha=sha(P/'center_match_geo_event_joint_16_1773_fixed_s1.npz'),replay_sha=sha(D/'REPLAY.npz'),capture_sha=sha(D/'CAPTURE.npz'),parity=d,clock_first=z['clock'][0].tolist(),clock_last=z['clock'][-1].tolist()),indent=2)+'\n')
print('CAPTURE',d,flush=True)
