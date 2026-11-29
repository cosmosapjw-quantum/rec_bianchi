"""Actual continuum-to-virtual weak form and positive energy-row closure.
Compare physical phase metric and native algebraic proxy without rate fitting."""
from pathlib import Path
import numpy as np,sys,json,hashlib,importlib.util
from scipy.constants import h,k,c,e
from numpy.polynomial.legendre import leggauss
D=Path(__file__).resolve().parent;R=D.parents[1];Y=D.parent/'r118c4ae_physical_moments';H=Path.home();B=H/'worktrees/bass-r109-native-20261124/research';W=B/'r118c4ae_weak_recoil';P=B/'r118c4af_positive_source'
sys.path.insert(0,str(R/'src'))
from full_bianchi_hyrec.recoil.original_hyrec_native import *
from full_bianchi_hyrec.recoil.original_hyrec_physical_flux import parse_original_hyrec_boundary_snapshot_csv
sp=importlib.util.spec_from_file_location('positive',P/'positive_graph.py');mod=importlib.util.module_from_spec(sp);sp.loader.exec_module(mod)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(a,b):return float(np.linalg.norm(a-b)/max(np.linalg.norm(b),1e-300))
def interpolation(x,y):
 j=np.searchsorted(y,x,side='right')-1;j=np.minimum(len(y)-2,j);assert j.min()>=0 and x[-1]<=y[-1]
 t=(x-y[j])/(y[j+1]-y[j]);P=np.zeros((len(x),len(y)));P[np.arange(len(x)),j]=1-t;P[np.arange(len(x)),j+1]=t
 assert P.min()>=0 and np.max(abs(P.sum(1)-1))<1e-15 and np.max(abs(P@y-x))<1e-12
 return P
def form(S,a):return float(.5*np.sum(-S*(a[:,None]-a[None,:])**2))
def main():
 tab=np.load(Y/'NATIVE_TABLE.npy');chart=np.load(W/'NATIVE_CHART.npz');nu=chart['nu'];ids=chart['indices'];deg=np.where(ids==1,3.,1.);md=np.load(Y/'MOMENTS.npz')
 # Q full actual original; recover exterior-to-selected native current at archived state.
 src=R/'archive/expanded/Full_Bianchi_HyRec_PR04C0C1A_split_domain_boundary_v0_55/pr04c_z1100.csv';s=parse_original_hyrec_boundary_snapshot_csv(src).trajectory
 o=np.load(D.parent/'r118c4ab_owner_decomposition/OWNERS.npz');Q=o['Q'];old=np.load(D.parent/'r118c4ad_correlated_events/EVENTS.npz')
 states=json.loads((B/'r118c4aa_calibrated_source/SOURCE_BINDING.json').read_text())['states'][1:];states+=[dict(name='native_snapshot',T=s.TM_eV_rescaled*e/k,nHI=s.nH_cm3*1e6*s.x1s,x=s.xHII)]
 rows=[];arr={};gl,gw=leggauss(16)
 for state in states:
  name=state['name'];a=np.load(W/name/'WEAK.npz');T=float(a['temperature']);wid=float(a['dnu']);nu0=float(a['nu0']);z0=float(a['z0']);x=(nu-nu0)/wid;nh=state['nHI']/(1-state['x']);x1=1-state['x'];assert x[0]<-21.25 and x[-1]>21.25
  # Original native conductance restricted to same physical spikes, all outer edges explicit.
  rates=populate_original_hyrec_diffusion(tab,T if name!='native_snapshot' else s.TM_eV_rescaled/K_B_EV_K);net=build_native_diffusion_network(rates)
  perm=np.r_[np.arange(40),80,np.arange(40,80)];q=net.generator_s_inv[np.ix_(perm,perm)]
  # native order: virtual indices100:179 plus centre at40
  ii=np.r_[np.arange(35,40),40,np.arange(41,46)];Qr=q[np.ix_(ii,ii)].copy();np.fill_diagonal(Qr,0.);np.fill_diagonal(Qr,-Qr.sum(0))
  pi=x1*deg*np.exp(-h*(nu-nu0)/(k*T));Cn=Qr*pi[None,:];Sn=-(Cn+Cn.T)/2;assert rel(Cn,Cn.T)<1e-6
  f=np.r_[x[0],(x[1:]+x[:-1])/2,x[-1]];v=(f[:-1]+f[1:])[:,None]/2+np.diff(f)[:,None]*gl/2;weights=np.diff(f)[:,None]*gw/2
  mass=8*np.pi*nu0**2*wid/c**3/nh*np.sum(weights*(1+wid*v/nu0)**2*np.exp(-h*wid*v/(k*T)),axis=1);assert min(mass)>0
  den=nh*z0;forms={};ref=None
  for n in [1,2,4,8]:
   xf=a[f'x{n}'];P0=interpolation(xf,x);Sf=a[f'S{n}']/den;E=P0.T@(a[f'E{n}']/den);Sg=P0.T@Sf@P0;Sg=(Sg+Sg.T)/2
   np.fill_diagonal(Sg,0.);np.fill_diagonal(Sg,-Sg.sum(0));L,co=mod.chain(x,E);assert rel(L@x,E)<1e-11 and rel(Sg@x,E)<1e-11
   forms[f'galerkin{n}']=Sg;forms[f'chain{n}']=L
   # Galerkin is positive semidefinite, not necessarily Markov; chain true physical stock generator.
   G=-L/mass[None,:];assert np.all(G-np.diag(G.diagonal())>=0) and np.max(abs(G.sum(0)))/np.max(abs(G))<1e-14 and np.linalg.norm(G@mass)/np.linalg.norm(L)<1e-14
  if name=='native_snapshot':
   ref=a['S0']/den;E=a['E0']/den;L,c0=mod.chain(x,E);forms['exact_weak']=ref;forms['exact_chain']=L;assert rel(Sn,md['native'])<1e-8
  else:ref=forms['galerkin8']
  forms['native']=Sn
  modes={'linear':x,'quadratic':x*x,'cubic':x**3,'smooth':np.sin(x/4),'localized':np.exp(-x*x/4)}
  if name=='native_snapshot':
   modes['archived']=md['act'];modes['candidate']=old['8_full_quantile_departure_v'][ids]/md['piN']
  cases=[]
  for kind,S in forms.items():
   errs=[]
   for tag,mode in modes.items():
    m=mode-mode.mean();N0=Sn@m;F=-S@m;form0=form(S,m);ref0=form(ref,m);nat=form(Sn,m)
    assert form0>=-1e-12*max(abs(ref0),abs(nat),1e-300)
    # Group currents (negative sign is net removal from the group).
    group=[float(F[:5].sum()),float(F[5]),float(F[6:].sum())];ratio=form0/max(ref0,1e-300)
    errs.append(dict(mode=tag,form_ratio_weak=ratio,form_ratio_native=form0/max(nat,1e-300),action_relative_weak=rel(F,-ref@m),energy_action_gross_relative=float(abs(x@F+x@(ref@m))/max(np.sum(abs(x*(ref@m))),1e-300)),group_currents=group,physical_relaxation_rayleigh=form0/max(np.sum(mass*(m-(mass@m)/mass.sum())**2),1e-300),proxy_relaxation_rayleigh=form0/max(np.sum(pi*(m-(pi@m)/pi.sum())**2),1e-300)))
   cases.append(dict(kind=kind,matrix_relative_weak=rel(S,ref),modes=errs,positive_offdiagonal_count=int(np.count_nonzero((S-np.diag(S.diagonal()))>0))))
   arr[f'{name}_{kind}']=S
  # Preserve outer native current separately at actual archived state.
  ext=None
  if name=='native_snapshot':
   qfull=Q@o['x'];qcut=Qr@o['x'][ids];outside=qfull[ids]-qcut;ext=outside.tolist();arr['native_outer_current']=outside
  rows.append(dict(source=name,T=T,nH_m3=nh,physical_mass=mass.tolist(),proxy_metric=pi.tolist(),physical_proxy_ratio=(mass/pi).tolist(),native_detailed_balance=rel(Cn,Cn.T),cases=cases,native_outer_current_per_H_s=ext,scope='fixed physical native spike chart; exact coarse weak only matched snapshot; other T coarse Galerkin on actual source fine grids; centre algebraic proxy remains non-stock in native model'))
  arr[f'{name}_x']=x;arr[f'{name}_mass']=mass;arr[f'{name}_pi']=pi
  print(name,'M2 ratios',[(r['kind'],r['modes'][0]['form_ratio_native'],r['modes'][1]['form_ratio_weak']) for r in cases],flush=True)
 out=dict(rows=rows,native_table_sha=sha(Y/'NATIVE_TABLE.npy'),native_chart_sha=sha(W/'NATIVE_CHART.npz'),positive_sha=sha(P/'POSITIVE.npz'),inputs={r['name']:sha(W/r['name']/'WEAK.npz') for r in states},scope='actual source weak forms, positive energy-row and mass dictionary; not admitted native physical owner replacement')
 (D/'COARSE.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n');np.savez_compressed(D/'COARSE.npz',**arr)
if __name__=='__main__':main()
