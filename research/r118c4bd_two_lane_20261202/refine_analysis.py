import json,numpy as np
from pathlib import Path
D=Path(__file__).parent
def rel(a,b):return float(np.linalg.norm(a-b)/max(np.linalg.norm(b),1e-300))
out={'native':{},'adaptive':{}}
for d in sorted(D.glob('native_*')):
 if not (d/'RESULT.json').exists():continue
 j=json.loads((d/'RESULT.json').read_text());a=np.load(d/'RECEIVING.npz');n=j['n'];r=j['rows'];s=r[n:]
 out['native'][d.name]=dict(prepared=j['prepared'],live=j['live'],status=j['status'],x_start=float(a['x'][n]),T_start=float(a['T_K'][n]),x_end=float(a['x'][-1]),T_end=float(a['T_K'][-1]),number_max=max(abs(v['number_ledger']) for v in r),energy_max=max(abs(v['energy_ledger']) for v in r),live_thermal_eV_H=max(abs(v['thermal']['energy']) for v in s),live_Rtheta=max(abs(v['thermal']['Rtheta']) for v in s),live_gas=max(abs(v['gas_residual']) for v in s),min_stock=min(v['min_stock'] for v in r),live_recoil=sum(v['thermal']['recoil'] for v in s),seconds=j['seconds'])
a=np.load(D/'native_0.034/RECEIVING.npz');b=np.load(D/'native_0.044/RECEIVING.npz');n=1134;m=1467
assert np.array_equal(a['u'][n:],b['u'][m:])
out['epoch_comparison']=dict(prep_stock_rel=rel(a['dy'][n],b['dy'][m]),receiving_stock_rel=max(rel(x,y) for x,y in zip(a['dy'][n:],b['dy'][m:])),last_stock_rel=rel(a['dy'][-1],b['dy'][-1]),last_dx=float(b['x'][-1]-a['x'][-1]),last_dT=float(b['T_K'][-1]-a['T_K'][-1]),outgoing_history_rel=rel(a['history_tail'][-16:],b['history_tail'][-16:]))
for p in sorted(D.glob('adaptive/*.csv')):
 if p.with_suffix('.exit').read_text().strip()!='0':continue
 a=np.genfromtxt(p,delimiter=',',names=True);h=a['T_K']-2.7255*np.exp(-a['u']);N=a['N'] if 'N' in a.dtype.names else a['Nphot_per_H']
 out['adaptive'][p.stem]=dict(accepted=len(a)-1,max_hot=float(max(h)),hot_u=float(a['u'][np.argmax(h)]),x_end=float(a['x'][-1]),T_end=float(a['T_K'][-1]),N_end=float(N[-1]),number_max=float(max(abs(a['number_res']))),energy_max=float(max(abs(a['energy_res'] if 'energy_res' in a.dtype.names else a['centered_energy_res']))),thermal_max=float(max(abs(a['thermal_eV_H']))),calls=int(a['calls'][-1]) if 'calls' in a.dtype.names else int(sum(a['iterations'])))
a=np.load(D/'native_0.034/RECEIVING.npz');n=1134
f=np.load(D/'native_0.034_fine/RECEIVING.npz');k=2268
assert np.array_equal(a['u'][n:],f['u'][k:])
out['time_comparison']=dict(prep_stock_rel=rel(a['dy'][n],f['dy'][k]),receiving_stock_rel=max(rel(x,y) for x,y in zip(a['dy'][n:],f['dy'][k:])),last_stock_rel=rel(a['dy'][-1],f['dy'][-1]),last_dx=float(f['x'][-1]-a['x'][-1]),last_dT=float(f['T_K'][-1]-a['T_K'][-1]),outgoing_history_rel=rel(a['history_tail'][-16:],f['history_tail'][-16:]))
(D/'C8_NUMERIC.json').write_text(json.dumps(out,indent=2)+'\n');print(out)
