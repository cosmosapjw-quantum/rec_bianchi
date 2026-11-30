from pathlib import Path
import numpy as np,json,math,hashlib
q=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
g=json.loads((q/'GOAL_SOURCE.json').read_text());assert g['history_sha']==sha(q/'HISTORY.npz') and g['raw_sha']==sha(q/'GOAL_SOURCE.npz')
z=np.load(q/'GOAL_SOURCE.npz');a=np.load(q/'HISTORY.npz');p=np.load(q.parent/'r118c4ao_event_nodes/GRAPH_fine.npz');m=int(p['inner_count']);ts=a['time_s'];A=a['activity'][:,m:];omega=z['omega'];ep=float(p['energy_offset_eV']);scale=float(p['scale']);old=np.load(q.parent/'r118c4al_geometric_owner/center_match_geo_event_joint_16_1773_fixed_s1.npz');new=np.load(q/'REPLAY.npz')
parity={k:new[k].tobytes()==old[k][:len(new[k])].tobytes() for k in ['gas_x','gas_T','dy','ledger','source','center']};assert all(parity.values()),parity
for r in g['rows']:
 ids=r['indices'];assert len(ids)==r['count'] and ids[0]==0 and ids[-1]==127
 b=np.array([np.interp(ts,ts[ids],A[ids,k]) for k in range(A.shape[1])]).T
 d=math.fsum(np.sum(omega*(b-A),axis=1))*ep*scale
 assert abs(d-r['signed_error_eV_H'])<1e-18
 if r['lane']!='uniform':
  c=z['goal_cost' if r['lane']=='goal_dp' else 'activity_cost'];obj=sum(c[i,j] for i,j in zip(ids[:-1],ids[1:]))
  assert abs(obj-r['objective'])<1e-12*max(obj,1e-300)
j=json.loads((q/'SCIENCE_AUDIT.json').read_text());j.update(bitwise_prefix=parity,goal_source_sha=sha(q/'GOAL_SOURCE.json'),goal_raw_sha=sha(q/'GOAL_SOURCE.npz'),goal_source_rows=g['rows'],goal_independent_replay='all 12 selected interpolation histories independently contracted with exact stored discrete source adjoint');(q/'SCIENCE_AUDIT.json').write_text(json.dumps(j,indent=2,allow_nan=False)+'\n');print('BITWISE AND SOURCE AUDIT',parity)
