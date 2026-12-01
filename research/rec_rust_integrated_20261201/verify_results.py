"""Audit archived numeric output and fixture bytes without changing evidence."""
import ast,csv,hashlib,json,math,re
from pathlib import Path
D=Path(__file__).resolve().parent
C=D.parents[1]/'rust/rec_microphysics'
A=C/'data/rec_integrated'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
for z in json.loads((D/'BINARY_BINDING.json').read_text()):
 p=A/z['file'];assert p.stat().st_size==z['bytes'] and sha(p)==z['sha256']
for name,z in json.loads((D/'QUADRATURE.json').read_text()).items():
 assert sha(A/name)==z['sha256']
donors=json.loads((D/'DONORS.json').read_text())
g=[z for z in donors if z['path'].endswith('/gauntff.dat')][0]
assert sha(A/'gauntff.dat')==g['sha256']
def parse(name,prefix):
 return [ast.literal_eval(s[s.index('['):]) for s in (D/name).read_text().splitlines() if s.startswith(prefix+',')]
a={k:parse('AUDIT.log',k)[0] for k in ['RECEIVER','DELAY_ADJOINT','QF_MEMORY','TILT','BERNSTEIN']}
a['RKTE']=parse('AUDIT.log','RKTE')
assert a['RECEIVER'][0]<1e-10 and a['RECEIVER'][4]==10016
assert a['DELAY_ADJOINT'][4]<1e-7 and a['QF_MEMORY'][0]<1e-12
assert a['QF_MEMORY'][1]>1e-8 and a['RKTE'][-1][4]<1e-9 and a['TILT'][1]<1e-12
r=parse('REPLAY.log','REPLAY')
assert len(r)==13 and max(z[0] for z in r)<1e-12
assert max(z[1] for z in r)<1e-10
rad=json.loads((D/'RADIAL_AUDIT.json').read_text())
assert len(rad['rows'])==30 and rad['maximum']<1e-7
atom={}
for n in [20,32,40]:
 rows=[[float(v) for v in s.split(',')[1:]] for s in (D/f'ATOM{n}.log').read_text().splitlines() if s.startswith('ATOM,')]
 assert len(rows)==9
 cold,eq,hot=rows[-3:]
 assert cold[10]>0 and eq[10]==0 and hot[10]<0
 atom[str(n)]=dict(alpha=cold[3:5],relative_to_canonical=[cold[3]/2.0889411275449835e-19,cold[4]/5.486159770088617e-19],return_coefficient=cold[10],return_eV_H=cold[10]*260164902.71003368*0.15983183721435287**2*2.651117307017614e-6/5.214431336164313e-14,partition=max(q[11] for q in rows),db=max(q[12] for q in rows))
live={}
for p in sorted(D.glob('LIVE_V2*.csv')):
 rows=[{k:float(v) for k,v in z.items()} for z in csv.DictReader(p.open())]
 assert len(rows)==int(p.stem.split('_N')[-1])+1
 assert all(all(math.isfinite(v) for v in z.values()) for z in rows)
 assert all(0<z['x']<1 and z['T_K']>0 and z['Nphot_per_H']>=0 for z in rows)
 keys=['number_res','centered_energy_res','gas_res','thermal_K','thermal_eV_H','atomic_ledger']
 maxima={k:max(abs(z[k]) for z in rows) for k in keys}
 for k,tol in zip(keys,[1e-13,1e-10,5e-12,5e-8,1e-10,1e-10]): assert maxima[k]<tol,(k,maxima[k])
 live[p.stem]=dict(steps=len(rows)-1,endpoint=rows[-1],max_abs=maxima,max_Tm_minus_Tr_K=max(z['T_K']-2.7255*math.exp(-z['u']) for z in rows),sha256=sha(p))
assert len(live)==4 and sum(z['steps'] for z in live.values())==1600
lines=(D/'TEST_FULL.log').read_text()
counts=re.findall(r'test result: ok\. (\d+) passed; (\d+) failed',lines)
assert counts and all(int(f)==0 for p,f in counts)
assert 'STANDALONE_PASS' in (D/'STANDALONE.log').read_text()
assert sha(D/'LIVE_FINAL_20_G140_N320.csv')==sha(D/'LIVE_V2_20_G140_N320.csv')
out=dict(scope='research-only, no original admission',tests_passed=sum(int(p) for p,f in counts),tests_failed=0,standalone=True,guarded_live_replay_byte_identical=True,radial_max_relative=rad['maximum'],atom=atom,live=live,source_factor_replay=dict(steps=len(r),max_relative=max(z[0] for z in r),max_transpose=max(z[1] for z in r)),audits=a,fixture_sha256={p.name:sha(p) for p in sorted(A.iterdir()) if p.is_file()})
(D/'VERIFICATION.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n')
print('PASS',out['tests_passed'],'tests;',sum(z['steps'] for z in live.values()),'live steps; radial max',rad['maximum'])
