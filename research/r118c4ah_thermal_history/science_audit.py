"""Recompute saved photon/thermal ledger identities in wider precision."""
from pathlib import Path
import json,hashlib,numpy as np,sys
D=Path(__file__).resolve().parent
KT=np.longdouble('1.5')*np.longdouble('1.380649e-23')*3000/np.longdouble('1.602176634e-19')
def main():
 sys.path.insert(0,str(D));import coupled_thermal as m;fhe=m.m0.context(128).model.f_he;rows=[]
 for p in sorted(D.glob('*_s*.json')):
  if p.name.endswith('_EXEC.json'):continue
  r=json.loads(p.read_text());q=p.with_suffix('.npz')
  if r.get('status')!='COMPLETE' or not q.exists():continue
  if r.get('code_sha')!=hashlib.sha256((D/'coupled_thermal.py').read_bytes()).hexdigest():continue
  z=np.load(q);L=z['ledger'].astype(np.longdouble);Y=z['dy'].astype(np.longdouble);sig=np.longdouble(r['scale_photons_H']);dn=np.sum(Y[1:]-Y[:-1],axis=1);nr=dn-L[:,2]-L[:,3];ng=np.sum(abs(Y[1:]-Y[:-1]),axis=1)+abs(L[:,2])+abs(L[:,3]);pn=float(max(abs(nr)/np.maximum(ng,1e-300)));assert pn<1e-5
  assert np.all((z['gas_x']>0)&(z['gas_x']<1)) and np.min(z['gas_T'])>0
  row=dict(name=p.stem,steps=len(L),number_recomputed_gross=pn,npz_sha=hashlib.sha256(q.read_bytes()).hexdigest(),summary_sha=hashlib.sha256(p.read_bytes()).hexdigest(),recoil_eV_H=float(np.sum(L[:,0])*sig))
  if r['thermal_mode']!='fixed':
   th=z['thermal'].astype(np.longdouble);xx=z['gas_x'].astype(np.longdouble);tt=z['gas_T'].astype(np.longdouble)/3000;U=KT*(1+np.longdouble(fhe)+xx)*tt;part=KT*(tt[1:]+tt[:-1])/2*np.diff(xx);owned=part if r['thermal_mode'].startswith('kinetic_') else 0
   rr=np.diff(U)-th[:,4]+th[:,5]+th[:,2]-owned;gg=abs(np.diff(U))+abs(th[:,4])+abs(th[:,5])+abs(th[:,2])+abs(owned);err=float(max(abs(rr)));gross=float(max(abs(rr)/np.maximum(gg,1e-300)));assert np.all((abs(rr)<5e-14)|(abs(rr)/np.maximum(gg,1e-300)<1e-8))
   pe=np.max(abs(th[:,1]-L[:,0]*sig));assert pe<5e-20
   row.update(gas_energy_recomputed_abs_eV_H=err,gas_energy_recomputed_gross=gross,gas_energy_cumulative_eV_H=float(sum(rr)),shared_recoil_abs_eV_H=float(pe),unbalanced_recoil_control_eV_H=float(sum(th[:,1]-th[:,2])),thermal_closed_under_named_provider=r['thermal_mode'].endswith('recoil'))
  rows.append(row)
 out=dict(rows=rows,extended_precision_bits=np.finfo(np.longdouble).nmant,code_sha=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),scope='independent recomputation of stored finite balances under explicitly named providers; no new source microphysics')
 (D/'SCIENCE_AUDIT.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
if __name__=='__main__':main()
