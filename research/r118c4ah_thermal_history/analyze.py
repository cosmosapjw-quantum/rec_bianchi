from pathlib import Path
import json,hashlib,numpy as np
D=Path(__file__).resolve().parent;O=D.parent/'r118c4ag_retarded_interface'
def get(name):
 j=json.loads((D/(name+'.json')).read_text());assert j['status']=='COMPLETE';return j,np.load(D/(name+'.npz'))
def main():
 a,A=get('cut_2_1773_kinetic_recoil_s1');b,B=get('cut_4_1773_kinetic_recoil_s1');z,Z=get('cut_2_1773_kinetic_zero_s1');f,F=get('cut_4_1773_fixed_s1');r,R=get('retain_4_1773_fixed_s1');t,T=get('cut_4_256_kinetic_recoil_s2')
 assert np.array_equal(A['u'],B['u']) and np.array_equal(A['u'],Z['u']) and np.array_equal(F['u'],R['u'])
 spec=dict(recoil_relative=(b['recoil_eV_H']-a['recoil_eV_H'])/a['recoil_eV_H'],recoil_difference_eV_H=b['recoil_eV_H']-a['recoil_eV_H'],terminal_x_difference=b['final_x']-a['final_x'],max_x_difference=float(max(abs(B['gas_x']-A['gas_x']))),terminal_T_difference_K=b['final_T_K']-a['final_T_K'])
 def faces(x):return np.r_[x[0],(x[:-1]+x[1:])/2,x[-1]]
 ca,fa=faces(A['x']),faces(B['x']);overlap=np.maximum(0,np.minimum(ca[1:,None],fa[None,1:])-np.maximum(ca[:-1,None],fa[None,:-1]));M=overlap/np.diff(fa)[None,:];assert np.max(abs(M.sum(0)-1))<1e-13
 proj=B['dy']@M.T;spec['terminal_stock_restricted_L1']=float(np.sum(abs(proj[-1]-A['dy'][-1]))/np.sum(abs(A['dy'][-1])));spec['stock_restriction']='conservative piecewise-constant overlap in fixed x-grid; finite diagnostic, not norm certificate'
 sense=dict(recoil_minus_control_T_K=a['final_T_K']-z['final_T_K'],max_T_difference_K=float(max(abs(A['gas_T']-Z['gas_T']))),recoil_minus_control_x=a['final_x']-z['final_x'],recoil_minus_control_photon_energy_eV_H=a['recoil_eV_H']-z['recoil_eV_H'],control_unbalanced_recoil_eV_H=z['photon_gas_recoil_mismatch'],control_role='gas recoil term omitted deliberately; not closed combined energy evolution')
 fixed=dict(recoil_relative=(b['recoil_eV_H']-f['recoil_eV_H'])/f['recoil_eV_H'],terminal_x_difference=b['final_x']-f['final_x'],terminal_T_difference_K=b['final_T_K']-f['final_T_K'])
 oldc=json.loads((O/'live_cut_2_1773_event.json').read_text());oldr=json.loads((O/'live_retain_2_1773_event.json').read_text())
 own=dict(n2_delta_x=oldr['final_x']-oldc['final_x'],n4_delta_x=r['final_x']-f['final_x'],n2_delta_recoil=oldr['recoil_eV_H']-oldc['recoil_eV_H'],n4_delta_recoil=r['recoil_eV_H']-f['recoil_eV_H'],cut_refinement_x=f['final_x']-oldc['final_x'],retain_refinement_x=r['final_x']-oldr['final_x'])
 assert np.array_equal(T['u'][::2],B['u'][:257]);sig=b['scale_photons_H'];base_E=float(B['ledger'][:256,0].sum()*sig)
 tim=dict(original_cells=256,fine_steps=512,recoil_base_eV_H=base_E,recoil_fine_eV_H=t['recoil_eV_H'],recoil_relative=(t['recoil_eV_H']-base_E)/base_E,terminal_x_difference=float(T['gas_x'][-1]-B['gas_x'][256]),max_common_x_difference=float(max(abs(T['gas_x'][::2]-B['gas_x'][:257]))),terminal_T_difference_K=float(T['gas_T'][-1]-B['gas_T'][256]),max_common_T_difference_K=float(max(abs(T['gas_T'][::2]-B['gas_T'][:257]))),scope='prefix only; no full-clock time convergence claim')
 inputs={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in D.glob('*1773*_s1.json') if not p.name.endswith('_EXEC.json')};inputs['cut_4_256_kinetic_recoil_s2.json']=hashlib.sha256((D/'cut_4_256_kinetic_recoil_s2.json').read_bytes()).hexdigest()
 out=dict(spectral=spec,recoil_sensitivity=sense,live_vs_fixed=fixed,ownership=own,time_prefix=tim,inputs=inputs,code_sha=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),status='FINITE_COMPARISONS_COMPLETE',scope='conditional prescribed-geometry finite models; original physical centre and kinetic provider obligations open')
 (D/'CONVERGENCE.json').write_text(json.dumps(out,indent=2)+'\n');np.savez_compressed(D/'RESTRICTION.npz',matrix=M,restricted_terminal=proj[-1],coarse_terminal=A['dy'][-1]);print(json.dumps(out,indent=2))
if __name__=='__main__':main()
