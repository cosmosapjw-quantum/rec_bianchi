"""Finite evidence audit; Python optional for auditing, not a runtime dependency."""
import json,re,hashlib
from pathlib import Path
import numpy as np
Q=Path(__file__).resolve().parent;W=Q.parents[1]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
j=json.loads((Q/'INPUTS.json').read_text())
for f in j['generated']:
 p=W/'rust/rec_microphysics/data/rec_autonomous'/f['file']
 assert p.stat().st_size==f['bytes'] and sha(p)==f['sha256'],p
res={}
for p in sorted(Q.glob('*.csv')):
 if not p.name.startswith(('AUTO','HYBRID','PRESCRIBED','FINITE')):continue
 a=np.genfromtxt(p,delimiter=',',names=True,dtype=None,encoding=None,ndmin=1)
 b=a[a['mode']=='live'];c=a[a['mode']=='prescribed']
 code=int(p.with_suffix('.exit').read_text())
 expected=1 if p.stem.startswith('AUTO') or p.stem.endswith('_64') else 0
 assert code==expected,(p,code)
 assert np.all(np.isfinite(a['x'])) and np.all(np.isfinite(a['T']))
 assert np.all((a['x']>0)&(a['x']<1))
 assert np.all(a['min_stock'][1:]>0)
 err=[float(max(abs(b[k]),default=0.)) for k in ['gas_res','thermal_K','energy_eV_H','nres','eres']]
 assert err[0]<1e-13 and err[1]<1.5e-8 and err[2]<5e-14
 if p.stem.startswith(('AUTO','HYBRID','PRESCRIBED')):assert max(a['T']-a['Tr'])<=1e-9
 res[p.stem]=dict(exit=code,prescribed=len(c),live=len(b),accepted=len(a)-1,terminal_x=float(a[-1]['x']),terminal_T=float(a[-1]['T']),max_hot_K=float(max(a['T']-a['Tr'])),max_residuals=err,repair_count=int(a[-1]['history_repairs']),sha256=sha(p))
r=np.loadtxt(Q/'REFERENCE.csv',delimiter=',');assert r.shape==(16,9)
assert np.max(r[:,1])<2e-7 and np.max(r[:,2])<2e-7
mem=np.array([json.loads(l) for l in (Q/'MEMORY_ACTUAL.jsonl').read_text().splitlines()]);assert mem.shape==(2,9)
adj=np.array([json.loads(l) for l in (Q/'LOCAL_RESPONSE.jsonl').read_text().splitlines()]);assert adj.shape==(4,10)
assert max(mem[:,3])<2e-10 and max(mem[:,4])<1e-12 and max(adj[:,7])<2e-6
cont=np.array(json.loads((Q/'CONTINUUM_192-1024.json').read_text())).reshape(-1,14)
ff=np.array([json.loads(l) for l in (Q/'FF_4096.jsonl').read_text().splitlines()])
moving=np.array([json.loads(l) for l in (Q/'MOVING_512.jsonl').read_text().splitlines()])
log=(Q/'FINAL_TEST.log').read_text()
pairs=re.findall(r'test result: ok\. (\d+) passed; (\d+) failed;',log)
assert int((Q/'FINAL_TEST.exit').read_text())==0
assert sum(int(y) for _,y in pairs)==0
summary=dict(runs=res,local_source_max=np.max(r[:,1:],axis=0).tolist(),memory=mem.tolist(),local_response=adj.tolist(),continuum=cont.tolist(),ff=ff.tolist(),moving=moving.tolist(),tests=sum(int(x) for x,_ in pairs),generated_hashes_verified=len(j['generated']))
(Q/'RESULTS.json').write_text(json.dumps(summary,indent=2,allow_nan=False)+'\n')
print('VERIFY_OK',summary['tests'],len(res),'lanes',sum(v['live'] for v in res.values()),'live steps',len(j['generated']),'fixture files')
