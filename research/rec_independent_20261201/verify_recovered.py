"""Reconcile interrupted C3 receipts with raw arrays, pinned input data and fresh runs.
Run from any directory: python verify_recovered.py --rerun-dir PATH --out PATH.
No reference runs are promoted to a full physical-history admission.
"""
from pathlib import Path
import argparse, hashlib, json, math
import numpy as np
D=Path(__file__).resolve().parent
R=D.parent.parent
ARCH=D.parent/'r118c4al_geometric_owner/center_match_geo_event_joint_16_1773_fixed_s1.npz'
def sha(path):
 h=hashlib.sha256()
 with Path(path).open('rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
def read(path): return json.loads(Path(path).read_text())
def inspect(path,receipt,source_hash):
 j=read(path); raw=path.with_suffix('.npz'); assert sha(raw)==j['raw_sha'],path
 assert j['archive_sha']==source_hash and receipt['exit']==0 and receipt['report'] is True
 rows=j['rows']; n=j['requested']; m=j['steps']; assert m==len(rows) and (j['status']=='COMPLETE')==(m==n)
 z=np.load(raw,allow_pickle=False); assert len(z['x'])==len(z['T_K'])==len(z['u'])==len(z['dy'])==m+1 and len(z['history'])==m
 for k in z.files: assert np.isfinite(z[k]).all(),(path,k)
 assert 0<z['x'].min()<=z['x'].max()<1 and z['T_K'].min()>0
 assert z['u'][0]==j['original_interval'][0]
 if m: assert np.all(np.diff(z['u'])>0)
 if m==n: assert z['u'][-1]==j['original_interval'][1]
 for i,r in enumerate(rows,1):
  t=r['thermal']; assert r['i']==i and r['x']==z['x'][i] and r['T_K']==z['T_K'][i] and r['u']==z['u'][i]
  assert r['min_stock']>0 and r['T_gap_K']>=-1e-8 and r['number_ledger']<1e-5 and r['energy_ledger']<1e-5
  assert abs(t['Rtheta'])<5e-12 and abs(t['identity_defect'])<1e-13
  assert abs(t['energy'])<5e-14 or abs(t['energy'])/max(sum(abs(t[k]) for k in ['delta_thermal','compton','adiabatic','recoil']),1e-300)<1e-8
 if j['prepared']:
  s=j['stationary']; assert s['min_stock']>0 and max(s['max_rel'],s['number_rel'],s['energy_rel'])<1e-8
 return dict(path=str(path.relative_to(D)),status=j['status'],accepted=m,requested=n,initial_x=float(z['x'][0]),end_x=float(z['x'][-1]),initial_T_K=float(z['T_K'][0]),end_T_K=float(z['T_K'][-1]),min_stock=min([r['min_stock'] for r in rows],default=None),max_abs_thermal_energy_eV_H=max([abs(r['thermal']['energy']) for r in rows],default=None),max_abs_Rtheta=max([abs(r['thermal']['Rtheta']) for r in rows],default=None),refusal=(j['refusal'] or {}).get('reason'),raw_sha=j['raw_sha'])
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--rerun-dir',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
 source_hash=sha(ARCH); rows=[]; graphs={}
 for prefix,receiptfile in [('', 'C3_EXECUTION.json'),('admissible','C3_ADMISSIBLE_EXECUTION.json')]:
  for item in read(D/receiptfile):
   p=D/prefix/(item['label']+'.json');j=read(p);rows.append(inspect(p,item,source_hash))
   for f,hh in j['graph_paths'].items():
    assert f not in graphs or graphs[f]==hh;graphs[f]=hh
 for f,hh in graphs.items(): assert sha(f)==hh,f
 x1=np.load(D/'capture_1_prepared.npz',allow_pickle=False);x8=np.load(D/'admissible/capture_8_prepared.npz',allow_pickle=False);x32=np.load(D/'admissible/capture_32_prepared.npz',allow_pickle=False)
 for z in [x8,x32]:
  assert np.array_equal(z['dy'][0],x1['dy'][0]);assert z['u'][0]==x1['u'][0] and z['u'][-1]==x1['u'][-1]
  assert z['x'][0]==x1['x'][0] and z['T_K'][0]==x1['T_K'][0]
 for f in ['capture_8_prepared','capture_32_prepared']:
  assert read(D/'admissible'/f'{f}.json')['stationary']['initial_stock_raw_sha']==sha(D/'capture_1_prepared.npz')
 replay=[]
 for rel in ['capture_1','capture_1_prepared','admissible/capture_8_prepared']:
  old=D/(rel+'.json');new=a.rerun_dir/(Path(rel).name+'.json');j1=read(old);j2=read(new)
  assert (j1['status'],j1['steps'],j1['requested'])==(j2['status'],j2['steps'],j2['requested'])
  assert sha(new.with_suffix('.npz'))==j2['raw_sha']
  z1=np.load(old.with_suffix('.npz'),allow_pickle=False);z2=np.load(new.with_suffix('.npz'),allow_pickle=False)
  assert set(z1.files)==set(z2.files)
  diffs={k:float(np.max(abs(z1[k]-z2[k]))) if z1[k].size else 0. for k in z1.files}
  assert all(np.array_equal(z1[k],z2[k]) for k in z1.files),(rel,diffs)
  replay.append(dict(lane=rel,status=j2['status'],steps=j2['steps'],max_array_diff=diffs,semantic_array_identity=True,replay_raw_sha=j2['raw_sha']))
 report=dict(scope='Interrupted C3 recovery; conditional first-interval result only; not full history or microscopic energy ownership',archive_sha=source_hash,verified_graph_files=graphs,campaign_records=len(rows),lanes=rows,common_prepared_stock_sha=sha(D/'capture_1_prepared.npz'),common_stock_endpoint_8_vs_32=dict(abs_dx=float(abs(x8['x'][-1]-x32['x'][-1])),abs_dT_K=float(abs(x8['T_K'][-1]-x32['T_K'][-1]))),common_stock_endpoint_1_vs_32=dict(abs_dx=float(abs(x1['x'][-1]-x32['x'][-1])),abs_dT_K=float(abs(x1['T_K'][-1]-x32['T_K'][-1]))),fresh_replays=replay,source_hashes={str(p.relative_to(R)):sha(p) for p in [D/'startup.py',D/'admissible.py',D/'test_startup.py',D.parent/'r118c4bc_hot_capture/hot.py',D.parent/'r118c4bc_hot_capture/thermal_math.py',D.parent/'r118c4ba_coupled_history/coupled.py']})
 a.out.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n');print('PASS',len(rows),'campaign receipts,',len(graphs),'graph inputs,',len(replay),'identical replay arrays');print('8 vs 32',report['common_stock_endpoint_8_vs_32']);print('1 vs 32',report['common_stock_endpoint_1_vs_32'])
if __name__=='__main__':main()
