"""Actual native HyRec second moment and COM source weak action on the same chart.
Native x is an algebraic occupation proxy, not a finite-cell photon stock.
"""
from pathlib import Path
import json,hashlib,sys
import numpy as np
from scipy.constants import h,k,c,e
D=Path(__file__).resolve().parent;R=D.parents[1];P=D.parent;B=Path.home()/'worktrees/bass-r109-native-20261124/research/r118c4ae_weak_recoil'
sys.path.insert(0,str(P/'r118c4w_constraint_h'));sys.path.insert(0,str(R/'src'))
from finite_h import context
from full_bianchi_hyrec.recoil.original_hyrec_physical_flux import *
from full_bianchi_hyrec.recoil.original_hyrec_native import *
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(a,b):return float(np.linalg.norm(a-b)/max(np.linalg.norm(b),1e-300))
def main():
 ctx=context(128);tab=np.column_stack((ctx.tab.energy_eV,ctx.tab.integrated_rates_s_inv.T));np.save(D/'NATIVE_TABLE.npy',tab)
 root=R/'archive/expanded/Full_Bianchi_HyRec_PR04C0C1A_split_domain_boundary_v0_55';rows=[];arr={}
 for z in [900,1100,1300]:
  path=root/f'pr04c_z{z}.csv';s=parse_original_hyrec_boundary_snapshot_csv(path).trajectory;T=s.TM_eV_rescaled/K_B_EV_K
  assert np.array_equal(tab[:,0],s.energy_eV)
  rate=populate_original_hyrec_diffusion(tab,T);assert np.array_equal(rate.Aup_s_inv,s.Aup_s_inv) and np.array_equal(rate.Adn_s_inv,s.Adn_s_inv)
  Q=np.zeros((313,313))
  for i in range(100,180):
   for j,r in [(i+3 if i!=139 else 1,s.Aup_s_inv[i]),(i+1 if i!=140 else 1,s.Adn_s_inv[i])]:
    if r:Q[j,i+2]+=r
  Q[141,1]=s.A2p_dn_s_inv;Q[142,1]=s.A2p_up_s_inv;np.fill_diagonal(Q,-Q.sum(0))
  idx=np.r_[np.arange(102,142),1,np.arange(142,182)];q=Q[np.ix_(idx,idx)];E=np.r_[s.energy_eV[100:140],E21_EV,s.energy_eV[140:180]]
  deg=np.where(idx==1,3.,1.);pi=s.x1s*deg*np.exp(-(E-E21_EV)/s.TM_eV_rescaled);C=q*pi[None,:];db=rel(C,C.T)
  assert db<1e-12
  D2=E21_EV**2*2*s.TM_eV_rescaled/M_H_EV_C2;bud=np.sum(q*(E[:,None]-E[None,:])**2,axis=0);mask=idx!=1;er=rel(bud[mask],D2*tab[100:180,1]);assert er<1e-10
  rows.append(dict(z=z,actual_z=s.z,source_sha=sha(path),T_K=T,native_detailed_balance=db,native_row_moment_relative=er,source_table_exact=True,scope='archived 81-state departure diffusion generator and source Eq70 row budget'))
  arr[f'{z}_C']=C;arr[f'{z}_pi']=pi;arr[f'{z}_row_moment']=bud
  if z!=1100:continue
  a=np.load(B/'native_snapshot/WEAK.npz');chart=np.load(B/'NATIVE_CHART.npz');x=chart['x'];ids=chart['indices'];nu=chart['nu'];wid=float(a['dnu']);nu0=float(a['nu0']);z0=float(a['z0']);assert len(ids)==len(x)==11
  # exact source units: K/(n_H z0), matching C4AD activity normalization.
  Ccom=a['S0']/(s.nH_cm3*1e6*z0);Ecom=a['E0']/(s.nH_cm3*1e6*z0);Mcom=a['M0']/(s.nH_cm3*1e6*z0)
  assert np.array_equal(x,a['x0'])
  Qr=Q[np.ix_(ids,ids)].copy();np.fill_diagonal(Qr,0.);np.fill_diagonal(Qr,-Qr.sum(0))
  dg=np.where(ids==1,3.,1.);eps=h*(nu-nu0)/(k*float(a['temperature']));pin=s.x1s*dg*np.exp(-eps)
  # Native equilibrium convention uses archived energies and native k_B; separately quantify drift.
  En=np.array([E21_EV if j==1 else s.energy_eV[j-2] for j in ids]);pi0=s.x1s*dg*np.exp(-(En-E21_EV)/s.TM_eV_rescaled)
  # compare in common relative activity normalization centered on nu0.
  fac=pin[np.where(ids==1)[0][0]]/pi0[np.where(ids==1)[0][0]]
  piN=pi0*fac;Cn=Qr*piN[None,:];Sn=-(Cn+Cn.T)/2
  Mnative=np.sum(Cn*(x[:,None]-x[None,:])**2,axis=0)
  jm=float(x@Sn@x);jcom=float(x@Ccom@x);assert abs(jcom-a['m2'].sum()/(s.nH_cm3*1e6*z0))/jcom<1e-9
  # Compare actual archived departures in same physical activity.
  dep=s.source_solution[ids];act=dep/piN
  native=Qr@dep;weak=-Ccom@act;weak-=0. # signed action, no rescale
  lin=(act.mean()+1e-16*x);fN=-Sn@lin;fC=-Ccom@lin
  direct_energy=-float(Ecom@(act-act.mean()));Eweak=float(x@weak)
  # Physical photon phase cell measure from explicitly chosen dual widths; centre is not a physical stock.
  faces=np.r_[x[0],(x[:-1]+x[1:])/2,x[-1]];l,r=faces[:-1],faces[1:];vol=8*np.pi*nu0**2*wid/c**3/(s.nH_cm3*1e6)*(r-l)*(1+wid/nu0*(r+l)+(wid/nu0)**2*(r*r+r*l+l*l)/3)
  # Illustrative test: if native proxy generator were a physical mass generator,
  # similarity would need constant V/(x1*g) on connected states for number conservation.
  ratio=vol/(s.x1s*dg);defect=float(np.linalg.norm(ratio@Qr)/max(np.linalg.norm(ratio)*np.linalg.norm(Qr,2),1e-300))
  rj=dict(native_jump2=jm,com_jump2=jcom,ratio=jcom/jm,row_ratios=np.divide(Mcom,Mnative,out=np.zeros_like(Mcom),where=Mnative>0).tolist(),native_row_jump2=Mnative.tolist(),com_row_jump2=Mcom.tolist(),native_common_balance=rel(Cn,Cn.T),physical_vs_native_pi_relative=rel(pin,piN),
     native_action_L1=float(np.sum(abs(native))),weak_action_L1=float(np.sum(abs(weak))),action_ratio=float(np.sum(abs(weak))/np.sum(abs(native))),action_relative=rel(weak,native),native_energy_action=float(x@native),weak_energy_action=Eweak,direct_energy_action=direct_energy,energy_row_error=float(abs(Eweak-direct_energy)/max(abs(Eweak),1e-300)),linear_activity_energy_ratio=float((x@fC)/(x@fN)),
     physical_dual_cell_volume=vol.tolist(),illustrative_proxy_to_stock_ratio=ratio.tolist(),proxy_similarity_left_null_defect=defect,scope='actual same z1100 finite support and exact integrated weak KHW moment; centre is algebraic occupation, dual-cell volume is an explicit diagnostic choice only; no source normalization fitted')
  arr.update(ids=ids,x=x,com=Ccom,native=Sn,act=act,com_action=weak,native_action=native,piN=piN,piPhysical=pin,volume=vol)
  rows[-1]['comparison']=rj
 (D/'MOMENTS.json').write_text(json.dumps(dict(rows=rows,table_sha=sha(D/'NATIVE_TABLE.npy'),weak_sha=sha(B/'native_snapshot/WEAK.npz'),chart_sha=sha(B/'NATIVE_CHART.npz')),indent=2,allow_nan=False)+'\n');np.savez_compressed(D/'MOMENTS.npz',**arr);print(json.dumps(rows,indent=2))
if __name__=='__main__':main()
