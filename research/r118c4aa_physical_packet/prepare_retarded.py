"""Rebind C4Y actual retarded owner to C4Z joined geometry and carried ray registry."""
from pathlib import Path
import subprocess as sp,hashlib,gzip,json
D=Path(__file__).resolve().parent;Y=D.parent/'r118c4y_physical_owner';Z=D.parent/'r118c4z_spectral_split';X=D.parent/'r118c4x_thomson_feedback';H=Path.home()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 v=json.loads((Y/'SOURCE_ID.json').read_text());vp='92a69a6b320ab67de9fee857d5a728ec3eaf31e7';hp='dda0fdb2be6aa961f8fa5f58194c1e923b92ee9d'
 vr=H/'worktrees/vigilode-vr0-mission-reset-20261129';ht=H/'Dropbox/bianchi/htt_base'
 same={}
 for f in ['directed','damped_moments']:
  src=sp.check_output(['git','-C',str(vr),'show',vp+':crates/rodas5p-core/src/'+f+'.rs'])
  same[f]=hashlib.sha256(src).hexdigest()==sha(X/'vig_bridge/src'/(f+'.rs'))
 assert all(same.values()),same
 for f,x in v['htt_files'].items():
  src=sp.check_output(['git','-C',str(ht),'show',hp+':'+x['path']])
  assert hashlib.sha256(src).hexdigest()==x['sha']==sha(Y/f)
 raw=gzip.decompress((X/'libvig.so.gz').read_bytes());assert hashlib.sha256(raw).hexdigest()==v['abi_sha']
 p=H/'r118c4aa_vig_target';assert not p.exists();p.mkdir();lib=p/'libc4x_vig_probe.so';lib.write_bytes(raw)
 v.update(vigilode_commit=vp,htt_commit=hp,source_byte_identity=same,abi_path=str(lib),joined_sha=sha(Z/'JOINED.npz'),prehistory_sha=sha(Z/'PREHISTORY.npz'))
 (D/'SOURCE_ID.json').write_text(json.dumps(v,indent=2)+'\n')
 (D/'thermal.py').write_bytes((Y/'thermal.py').read_bytes())
 s=(Y/'absolute_updated.py').read_text()
 a="phys=np.load(D/'PHYSICAL2.npz')";assert s.count(a)==1;s=s.replace(a,"phys=np.load(P/'r118c4z_spectral_split/JOINED.npz')")
 a="c1=copy(c);c1.clock=SimpleNamespace(S=lambda u:-.5*c.clock.S(u) if u<he[0] else sh(u));m=Map(c1,1.)"
 b="""c1=copy(c);c1.clock=SimpleNamespace(S=lambda u:-.5*c.clock.S(u) if u<he[0] else sh(u))
 # Early donor normal ray registry carried to the join, then relative ray evolution.
 Fjoin=phys['base_y'][0,27:36].reshape(3,3)
 pjoin=c.n@np.linalg.inv(Fjoin);djoin=np.linalg.norm(pjoin,axis=1)
 c1.n=pjoin/djoin[:,None];c1.w=c.w/djoin**3;c1.w=c1.w/c1.w.sum()
 np.savez_compressed(D/'RAY_JOIN.npz',n0=c.n,w0=c.w,Fjoin=Fjoin,n=c1.n,w=c1.w)
 m=Map(c1,1.)"""
 assert s.count(a)==1;s=s.replace(a,b)
 s=s.replace("sha(D/'PHYSICAL2.npz')","sha(P/'r118c4z_spectral_split/JOINED.npz')")
 s=s.replace("physical-clock absolute retarded HyRec; finite gas+controlled reservoir energy exchange if reservoir case; frozen coefficients and linearly varying reference Tr; reduced geometry, not full autonomous spectral E-B","joined physical-clock retarded HyRec; early donor ray registry carried to join; conditional prescribed reduced geometry; not full autonomous spectral E-B")
 (D/'retarded.py').write_text(s)
 print('source reuse verified',same,v['abi_sha'],flush=True)
if __name__=='__main__':main()
