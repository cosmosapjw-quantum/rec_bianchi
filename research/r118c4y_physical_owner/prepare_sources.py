"""Immutable source receipts and a recovered pinned VigilODE ABI."""
from pathlib import Path
import hashlib,json,subprocess as sp,gzip
D=Path(__file__).resolve().parent;P=D.parent;X=P/'r118c4x_thomson_feedback';H=Path.home();HT=H/'Dropbox/bianchi/htt_base';V=H/'vigilode'
HP='e73f0a2d3953a96025fb2ba4308c5b31e23d0218';VP='122b6487ffe81055273cb6d98b9d68950d4e6194'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def blob(repo,pin,file):return sp.check_output(['git','-C',str(repo),'show',pin+':'+file])
def main():
 src={}
 for file in ['htt/bass/background/constraints.py','htt/bass/background/rhs.py','htt/bass/background/bi_continuation/dynamics.py','htt/bass/closure/stiff_closure.py']:
  p=D/('htt_'+Path(file).name);p.write_bytes(blob(HT,HP,file));src[p.name]=dict(path=file,sha=sha(p))
 old=json.loads((X/'VIG_ID.json').read_text());same={}
 for f in ['directed','damped_moments']:
  p='crates/rodas5p-core/src/'+f+'.rs';raw=blob(V,VP,p);q=X/'vig_bridge/src'/(f+'.rs');same[f]=hashlib.sha256(raw).hexdigest()==sha(q)
 assert all(same.values()),same
 raw=gzip.decompress((X/'libvig.so.gz').read_bytes());assert hashlib.sha256(raw).hexdigest()==old['binary_sha']
 # Recovered source-verified library in temporary experiment directory; retain original compressed binary only.
 tmp=H/'r118c4y_vig_target';assert not tmp.exists();tmp.mkdir();(tmp/'libc4x_vig_probe.so').write_bytes(raw)
 o=dict(htt_commit=HP,htt_files=src,vigilode_commit=VP,prior_vigilode_commit=old['commit'],source_byte_identity=same,abi_sha=old['binary_sha'],abi_path=str(tmp/'libc4x_vig_probe.so'),compressed_source_sha=sha(X/'libvig.so.gz'))
 (D/'SOURCE_ID.json').write_text(json.dumps(o,indent=2)+'\n');print(json.dumps(o,indent=2))
if __name__=='__main__':main()
