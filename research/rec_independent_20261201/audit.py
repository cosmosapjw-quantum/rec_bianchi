"""Independent saved-result and source-identity audit; no production re-execution."""
from pathlib import Path
import hashlib,json,math,re,subprocess as sp
import numpy as np
D=Path(__file__).resolve().parent;R=D.parent;P=D.parents[1]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def put(p,v):Path(p).write_text(json.dumps(v,indent=2,allow_nan=False)+'\n')
def main():
 c1=read(D/'C1_RESULT.json');c2=read(D/'C2_RESULT.json')
 with np.load(D/'C1_CURVES.npz') as a:
  assert len(c1['lanes'])==8
  for key in c1['lanes']:
   assert np.all(np.diff(a[key+'_u'])>0) and len(a[key+'_x'])==701
   assert np.all((a[key+'_x']>0)&(a[key+'_x']<1))
  for key,v in c1['comparisons'].items():
   for k,q in v.items():assert abs(float(np.max(abs(a[key+'_'+k]-a['emla_fine_'+k])))-q)<1e-15
  assert c1['comparisons']['emla']['x']<1e-8 and c1['comparisons']['emla_bdf']['x']<1e-8
 with np.load(D/'C2_MOMENTS.npz') as a:
  x=a['values'];j=a['knot_jumps'];assert len(x)==7900 and x.shape[1]==12 and len(j)==3600
  assert np.isfinite(x).all() and x[:,-4:].min()>0.
  assert c2['mean_negative']==c2['variance_negative']==0
  assert c2['provider_parity']<1e-11 and c2['finite_diff_max']<1e-5
 archive=R/'r118c4al_geometric_owner/center_match_geo_event_joint_16_1773_fixed_s1.npz'
 h=np.load(archive);a0=h['u'][0];a1=h['u'][1]
 tables=[];refs={};raw_files={};max_energy=0.;max_number=0.;max_spec=0.;minstock=1e100
 fixed=np.load(D/'capture_1_prepared.npz')['dy'][0]
 for group,path,execfile in [('original',D,'C3_EXECUTION.json'),('admissible',D/'admissible','C3_ADMISSIBLE_EXECUTION.json')]:
  for rec in read(D/execfile):
   label=rec['label'];assert rec['exit']==0 and rec['report']
   r=read(path/(label+'.json'));assert r['archive_sha']==sha(archive)
   for f,dig in r['graph_paths'].items():assert sha(f)==dig;refs[f]=dig
   n=r['requested'];p=path/(label+'.npz')
   assert p.is_file() and r['raw_sha']==sha(p)
   raw_files[str(p.relative_to(D))]=sha(p)
   with np.load(p) as a:
    assert a['x'][0]==h['gas_x'][0] and abs(a['T_K'][0]-h['gas_T'][0])<1e-11
    assert len(a['x'])==r['steps']+1 and a['dy'].shape==(r['steps']+1,561)
    assert a['history'].shape==(r['steps'],32,314,7)
    assert np.array_equal(a['u'],np.linspace(a0,a1,n+1)[:r['steps']+1])
    assert np.isfinite(a['dy']).all() and np.isfinite(a['history']).all()
    if not r['prepared']:assert np.array_equal(a['dy'][0],h['dy'][0])
    if group=='admissible' and r['prepared']:assert np.array_equal(a['dy'][0],fixed)
    if r['status']=='COMPLETE':assert a['u'][-1]==a1 and r['steps']==n
    else:assert r['status']=='REFUSED' and r['refusal'] and r['steps']<n
    rr=dict(group=group,label=label,steps=r['steps'],requested=n,status=r['status'],endpoint_x=float(a['x'][-1]),endpoint_T=float(a['T_K'][-1]),endpoint_gap_K=float(3028.030500000001*np.exp(a0-a['u'][-1])-a['T_K'][-1]),initial_stock_norm=float(np.linalg.norm(a['dy'][0])),seconds=r['seconds'],refusal=r['refusal']['reason'] if r['refusal'] else None)
    if r['refusal']:
     sm=r['refusal'].get('samples',[])
     rr.update(valid_samples=len(sm),invalid_probes=len(r['refusal'].get('invalid_probes',[])),max_sample_Rtheta=max((v['Rtheta'] for v in sm),default=None))
    if r['prepared']:
     ss=r['stationary'];assert ss['min_stock']>0 and ss['max_rel']<1e-8 and ss['number_rel']<1e-8 and ss['energy_rel']<1e-8
     rr['stationary']=ss
    for q in r['rows']:
     assert q['min_stock']>0 and q['T_K']<=q['Tr_K']+1e-8 and abs(q['thermal']['Rtheta'])<5e-12
     assert abs(q['thermal']['identity_defect'])<1e-13 and q['number_ledger']<1e-5 and q['energy_ledger']<1e-5
     max_energy=max(max_energy,abs(q['thermal']['energy']));max_number=max(max_number,q['number_ledger']);max_spec=max(max_spec,q['energy_ledger']);minstock=min(minstock,q['min_stock'])
    tables.append(rr)
 assert len(tables)==18
 def row(group,label):return next(t for t in tables if t['group']==group and t['label']==label)
 a=row('original','capture_1');prior=read(R/'r118c4bc_hot_capture/BOUNDARY.json');assert abs(a['max_sample_Rtheta']-prior['capture_Rtheta'])<1e-13
 prepared=[row('original','capture_1_prepared'),row('admissible','capture_8_prepared'),row('admissible','capture_32_prepared')]
 assert all(r['status']=='COMPLETE' for r in prepared)
 assert not any(r['status']=='COMPLETE' for r in tables if 'capture' in r['label'] and 'prepared' not in r['label'])
 cap=[row('original',f'capacity_{n}') for n in [1,8,32]];assert all(r['status']=='COMPLETE' for r in cap)
 for r in tables:
  print(r['group'],r['label'],r['status'],r['steps'],r['endpoint_x'],r['endpoint_T'],r.get('max_sample_Rtheta'),flush=True)
 delta=lambda a,b:dict(x=abs(a['endpoint_x']-b['endpoint_x']),T_K=abs(a['endpoint_T']-b['endpoint_T']))
 result=dict(scope='actual C4BC first interval only; 18 bounded lanes; separate stationary initial condition counterfactual, not actual history or admissibility of canonical initial state',lanes=tables,archive_sha=sha(archive),graph_paths=refs,raw_files=raw_files,max_thermal_energy_residual=max_energy,max_number_ledger=max_number,max_spectral_energy_ledger=max_spec,min_stock=minstock,same_prepared_stock=dict(n1_n8=delta(prepared[0],prepared[1]),n8_n32=delta(prepared[1],prepared[2]),departure_to_initial_Planck=prepared[0]['stationary']['departure_photons_per_H']/prepared[0]['stationary']['initial_photons_per_H']),capacity_refinement=dict(n1_n8=delta(cap[0],cap[1]),n8_n32=delta(cap[1],cap[2])),prior_boundary_sha=sha(R/'r118c4bc_hot_capture/BOUNDARY.json'),completed=sum(r['status']=='COMPLETE' for r in tables),refused=sum(r['status']!='COMPLETE' for r in tables),accepted_steps=sum(r['steps'] for r in tables))
 put(D/'C3_RESULT.json',result)
 print('AUDIT PASS',result['completed'],result['refused'],result['accepted_steps'],result['same_prepared_stock'],max_energy,max_number,max_spec)
if __name__=='__main__':main()
