"""Verify actual run receipts and state arrays; not a full repository test."""
import json, hashlib, pathlib, numpy as np, subprocess
D=pathlib.Path(__file__).resolve().parent
R=D.parents[1]
def read(p):return json.loads((D/p).read_text())
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def write(p,d):(D/p).write_text(json.dumps(d,indent=2,allow_nan=False)+'\n')
expected={'capacity_16_s0.0006_p1':17,'capacity_32_s0.0006_p1':33,'capture_16_s0.0006_p1':0,'extend_capacity_32_16_r1':13,'extend_capacity_32_16_r2':27,'extend_capacity_32_4_r1_ret8':4,'finite_N20_16_r1':16,'finite_N20_16_r1_splice13':3,'finite_N8_16_r1':16,'finite_pre_N20_16_p16':32,'finite_pre_N20_32_p16':48,'finite_pre_N8_16_p16':32,'prescribed_16_s0.0006_p1':17,'prescribed_32_s0.0006_p1':33}
refused={'capture_16_s0.0006_p1','extend_capacity_32_16_r1','extend_capacity_32_16_r2'}
rows={}; graphs={}; corrections={}
for name,n in expected.items():
 j=read(name+'/RESULT.json'); p=D/name/'RESULT.npz'; assert sha(p)==j['raw_sha']; assert j['accepted']==n==len(j['rows']); assert j['status']==('REFUSED' if name in refused else 'COMPLETE');
 with np.load(p,allow_pickle=False) as z:
  assert z['u'].shape==z['x'].shape==z['T_K'].shape==(n+1,);assert z['dy'].shape==(n+1,561);assert z['history'].shape==(n,32,314,7);assert np.all(np.diff(z['u'])>0);assert np.all(np.isfinite(z['dy'])) and np.all(np.isfinite(z['history']));assert np.all((z['x']>=0)&(z['x']<=1)) and np.all(z['T_K']>0)
  for k in ['u','x','T_K']:assert np.allclose(z[k][1:],[v[k] for v in j['rows']],rtol=0,atol=1e-10)
  if j.get('pre'):
   npre=j['n'];occ=float(np.max(abs(z['history'][:npre])));old=j['pre']['max_departure_occupation'];corrections[name]={'reported':old,'corrected':occ,'old_divided_by_corrected':old/occ};assert np.isclose(old/occ,1e-14,rtol=1e-9,atol=0)
  if name.startswith('finite_pre'):assert np.max(np.abs(z['dy'][0]))==0
  rr=j['rows'];live=[v for v in rr if v.get('mode')!='prescribed'];row={'status':j['status'],'accepted':n,'end_u':float(z['u'][-1]),'end_x':float(z['x'][-1]),'end_T_K':float(z['T_K'][-1]),'hot_steps':sum(v['T_K']>v['Tr_K'] for v in rr),'max_T_minus_Tr_K':max([v['T_K']-v['Tr_K'] for v in rr],default=None),'min_stock':min([v['min_stock'] for v in rr],default=None),'max_number_ledger':max([abs(v['number_ledger']) for v in rr],default=0),'max_energy_ledger':max([abs(v['energy_ledger']) for v in rr],default=0),'max_live_gas_residual':max([abs(v['gas_residual']) for v in live],default=0),'max_live_thermal_energy':max([abs(v['thermal']['energy']) for v in live],default=0)}
  assert row['max_live_gas_residual']<1e-10 and row['max_live_thermal_energy']<1e-10;assert row['max_number_ledger']<1e-8 and row['max_energy_ledger']<1e-7;assert n==0 or row['min_stock']>0
  if name.startswith('finite'):assert all(.9995<=v['ratio']<=1.0005 for v in rr);assert sha(D/f'FINITE_{j["N"]}_TABLE.npz')==j['table_sha']
  rows[name]=row
 for path,h in j['graph_paths'].items():assert sha(path)==h;graphs[path]=h
m={}
for name in ['capacity_16_s0.0006_p1','prescribed_32_s0.0006_p1']:
 j=read(name+'/MATCHED.json');assert j['raw_sha']==sha(D/name/'RESULT.npz');assert [(x['case'],x['status']) for x in j['rows']]==[('both','COMPLETE'),('stock_only','COMPLETE'),('history_only','REFUSED'),('neither','REFUSED')];m[name]=j['rows'];assert j['physical_max_departure_occupation']==corrections[name]['corrected']
g=read('graph_3031/EVENT.json');assert sha(D/'graph_3031/EVENT.npz')==g['sha'];assert [x['nodes'] for x in g['rows']]==[281,561];assert all(x['positive_offdiagonal']==0 and x['symmetry']==0 and x['energy_row_relative']<1e-12 for x in g['rows'])
for x in read('FINITE_PROVIDER.json')['models']:assert sha(D/f'FINITE_{x["N"]}_TABLE.npz')==x['sha']
a=read('ATOMIC_RETURN.json');a20=read('ATOMIC_NMAX_EXTENSION.json')[-1];assert a20['N']==20 and a20['return_eV_per_H_first_interval']>0 and a['missing_cooling_C4BC_eV_per_H']<0
adj=read('LOCAL_ADJOINT.json');assert sha(D/'LOCAL_ADJOINT.npz')==adj['raw_sha'];assert adj['source_sha']==sha(D/'extend_capacity_32_16_r1/RESULT.npz');assert adj['pre_sha']==sha(D/'capacity_32_s0.0006_p1/RESULT.npz');assert adj['N']==13 and adj['dimensions']==563 and adj['max_incoming_retarded']<adj['u0'] and adj['max_blue_retarded']<adj['u0'];assert max(x['relative'] for x in adj['dot_tests'])<1e-12;assert max(x['relative'] for x in adj['nonlinear_FD'])<1e-6
with np.load(D/'finite_pre_N20_16_p16/RESULT.npz') as a16,np.load(D/'finite_pre_N20_32_p16/RESULT.npz') as a32:
 ids=np.r_[np.arange(0,33,2),np.arange(33,49)];assert np.allclose(a16['u'],a32['u'][ids],rtol=0,atol=1e-13);assert a16['x'][0]==a32['x'][0] and a16['T_K'][0]==a32['T_K'][0];refinement={'endpoint_dx':float(abs(a16['x'][-1]-a32['x'][-1])),'endpoint_dT_K':float(abs(a16['T_K'][-1]-a32['T_K'][-1])),'max_shared_clock_dx':float(np.max(abs(a16['x']-a32['x'][ids]))),'max_shared_clock_dT_K':float(np.max(abs(a16['T_K']-a32['T_K'][ids])))}
assert rows['finite_pre_N20_32_p16']['hot_steps']>0
out=dict(status='PASS scoped receipt/array/source invariants',runs=rows,graph_hashes=graphs,occupation_diagnostic_corrections=corrections,finite_N20_prehistory_refinement=refinement,atomic_N20_heat_eV_H=a20['return_eV_per_H_first_interval'],atomic_N20_alpha_ratios=a20['alpha_relative_to_canonical'],adjoint_max_dot_error=max(x['relative'] for x in adj['dot_tests']),adjoint_max_FD_error=max(x['relative'] for x in adj['nonlinear_FD']))
write('VERIFICATION.json',out);print(json.dumps(out,indent=2)); print('PASS',len(rows),'run receipts',len(graphs),'graphs')
