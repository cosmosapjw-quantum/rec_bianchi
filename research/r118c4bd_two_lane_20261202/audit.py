from pathlib import Path
import hashlib,json,numpy as np
D=Path(__file__).parent
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
rows=[]
for d in sorted(D.glob('native_*')):
 if not d.is_dir():continue
 j=json.loads((d/'RESULT.json').read_text());l=json.loads((d/'RAW_LOCATOR.json').read_text());p=Path(l['full_archive'])
 assert sha(p)==l['sha256']==j['raw_sha'];assert sha(d/'RECEIVING.npz')==l['published_sha256']
 z=np.load(p);v=np.load(d/'RECEIVING.npz');n=j['n'];assert j['prepared']==n and j['live']==16 and j['accepted']==n+16
 for k in ['u','x','T_K','dy','clock','xref','tref']:assert np.array_equal(z[k],v[k])
 h=z['history'];assert np.isfinite(h).all() and np.array_equal(h[n-1:],v['history_tail'])
 for r in j['rows'][n:]:
  assert r['min_stock']>0 and abs(r['gas_residual'])<1e-13 and abs(r['thermal']['Rtheta'])<5e-12 and abs(r['thermal']['energy'])<5e-14
 rows.append(dict(name=d.name,raw_bytes=p.stat().st_size,history_shape=list(h.shape),prepared=n,live=16,sha=l['sha256']))
 del h;z.close()
for p in sorted((D/'adaptive').glob('*.csv')):
 assert p.with_suffix('.exit').read_text().strip()=='0'
 a=np.genfromtxt(p,delimiter=',',names=True);assert np.isfinite(a.view(float)).all() and np.all(np.diff(a['u'])>0) and abs(a['u'][-1]+7.013015789639631)<1e-13
 assert max(abs(a['number_res']))<1e-13 and max(abs(a['thermal_eV_H']))<1e-10
o=dict(native=rows,adaptive_verified=len(list((D/'adaptive').glob('*.csv'))))
(D/'C9_AUDIT.json').write_text(json.dumps(o,indent=2)+'\n');print(o)
