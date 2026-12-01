import hashlib,json,numpy as np,sys,shutil
from pathlib import Path
D=Path(__file__).resolve().parent
O=Path.home()/'research_cycle_backups/brr_c4bd_20261202/rec/native_raw';O.mkdir(parents=True,exist_ok=True)
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for a in iter(lambda:f.read(4*1024*1024),b''):h.update(a)
 return h.hexdigest()
for d in sorted(D.glob('native_*')):
 p=d/'RESULT.npz'
 if not p.exists():continue
 j=json.loads((d/'RESULT.json').read_text());assert sha(p)==j['raw_sha']
 n=j['n'];z=np.load(p);a=z['history'];i=min(n,len(a))
 np.savez_compressed(d/'RECEIVING.npz',u=z['u'],x=z['x'],T_K=z['T_K'],dy=z['dy'],clock=z['clock'],xref=z['xref'],tref=z['tref'],history_tail=a[max(0,i-1):],history_start_index=max(0,i-1))
 z.close();del a
 dest=O/(d.name+'.npz')
 assert not dest.exists()
 shutil.move(p,dest);assert sha(dest)==j['raw_sha']
 (d/'RAW_LOCATOR.json').write_text(json.dumps(dict(full_archive=str(dest),sha256=sha(dest),bytes=dest.stat().st_size,published='RECEIVING.npz',published_sha256=sha(d/'RECEIVING.npz'),full_history_retained_locally=True),indent=2)+'\n')
 print(d.name,dest.stat().st_size,sha(dest),flush=True)
