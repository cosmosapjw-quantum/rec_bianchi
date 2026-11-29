"""Cross-evaluate actual native and all matched COM candidates at identical states."""
from pathlib import Path
import sys,json,hashlib
import numpy as np
from scipy.constants import h,k
D=Path(__file__).resolve().parent;R=D.parents[1];Y=D.parent/'r118c4ad_correlated_events'
sys.path.insert(0,str(R/'src'))
from full_bianchi_hyrec.recoil.original_hyrec_physical_flux import parse_original_hyrec_boundary_snapshot_csv
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 z=np.load(D/'MOMENTS.npz');j=np.load(Y/'EVENTS.npz');s=parse_original_hyrec_boundary_snapshot_csv(R/'archive/expanded/Full_Bianchi_HyRec_PR04C0C1A_split_domain_boundary_v0_55/pr04c_z1100.csv').trajectory
 idx=z['ids'];xx=z['x'];pi=z['piN'];deg=np.where(idx==1,3.,1.);rb=1/np.exp(-h*0 if False else np.zeros(len(idx))) # replaced below
 b=np.array([1/np.expm1(10.198825/s.TR_eV_rescaled) if a==1 else s.blackbody_occupation[a-2] for a in idx])
 # same source E21 constant as C4AD
 from full_bianchi_hyrec.recoil.original_hyrec_native import E21_EV
 b[idx==1]=1/np.expm1(E21_EV/s.TR_eV_rescaled)
 q=np.load(Path.home()/'worktrees/bass-r109-native-20261124/research/r118c4ab_chart_coupling/native_snapshot/INTEGRATED.npz');chart=np.load(Path.home()/'worktrees/bass-r109-native-20261124/research/r118c4ae_weak_recoil/NATIVE_CHART.npz');rb=np.exp(h*(chart['nu']-float(q['nu0']))/(k*float(q['temperature'])));Sn=z['native'];S=z['com'];states={'archived':s.source_solution,'independent':j['8_full_independent_departure_v'],'quantile':j['8_full_quantile_departure_v']}
 rows=[]
 for name,v in states.items():
  act=v[idx]/pi;d=v[idx]/(s.x1s*deg);prod=b[:,None]*d[None,:]+d[:,None]*b[None,:]+d[:,None]*d[None,:]
  Fnative=-Sn@act;Fweak=-S@act
  for mode in ['independent','quantile']:
   C=j[f'8_full_{mode}_departure_C'];assert np.array_equal(idx,j[f'8_full_{mode}_departure_idx'])
   F=(C*(rb[None,:]*(d[None,:]+prod)-rb[:,None]*(d[:,None]+prod))).sum(1)
   if name==mode:assert np.linalg.norm(F-j[f'8_full_{mode}_departure_F'])/np.linalg.norm(F)<1e-9
   rows.append(dict(state=name,operator=mode,native_L1=float(np.sum(abs(Fnative))),com_L1=float(np.sum(abs(F))),weak_L1=float(np.sum(abs(Fweak))),com_native_ratio=float(np.sum(abs(F))/np.sum(abs(Fnative))),weak_native_ratio=float(np.sum(abs(Fweak))/np.sum(abs(Fnative))),com_energy=float(xx@F),weak_energy=float(xx@Fweak),native_energy=float(xx@Fnative)))
 (D/'CROSS_ACTION.json').write_text(json.dumps(dict(rows=rows,moments_sha=sha(D/'MOMENTS.npz'),prior_events_sha=sha(Y/'EVENTS.npz'),scope='same-state action comparison; native detailed-balance conductance symmetrized at roundoff; weak dilute and graph nonlinear represented models'),indent=2)+'\n')
 print(json.dumps(rows,indent=2))
if __name__=='__main__':main()
