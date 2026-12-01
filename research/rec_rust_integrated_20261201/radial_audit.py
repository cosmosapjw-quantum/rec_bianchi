"""Independent comparison of the Rust Coulomb integrals to 70-digit hypergeometric evaluations."""
import sys,json
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'rec_causal_preparation_20261201'))
from atomic_extension import high
rows={}
for s in (D/'AUDIT.log').read_text().splitlines():
 if not s.startswith('RADIAL,'):continue
 _,n,l,L,E,v=s.split(',')
 key=(int(n),int(l),int(L),float(E))
 if key in rows:continue
 ref=high(*key)
 err=abs(float(v)-ref)/max(abs(ref),1e-280)
 rows[key]=dict(n=key[0],l=key[1],L=key[2],E=key[3],rust=float(v),mp70=ref,relative=err)
 print(key,err,flush=True)
out=dict(rows=list(rows.values()),maximum=max(r['relative'] for r in rows.values()))
(D/'RADIAL_AUDIT.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n')
assert len(rows)==30 and out['maximum']<1e-7,out['maximum']
print('PASS',len(rows),out['maximum'])
