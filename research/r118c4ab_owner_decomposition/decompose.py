"""Exact original native departure-source separation; no physical 2p photon equivalence."""
from pathlib import Path
import sys,json,hashlib,math
import numpy as np
from scipy.linalg import solve
from scipy.constants import h,k,c,e
D=Path(__file__).resolve().parent;R=D.parents[1];sys.path.insert(0,str(R/'src'))
from full_bianchi_hyrec.recoil.original_hyrec_physical_flux import *
from full_bianchi_hyrec.recoil.original_hyrec_native import E21_EV
from full_bianchi_hyrec.recoil import pair_cell_conductance as PCC
from full_bianchi_hyrec.recoil.nonlinear_bose_runtime import CollisionNetwork
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(a,b):return float(np.linalg.norm(a-b)/max(np.linalg.norm(b),1e-300))
def scaled(A,b):
 w=np.max(abs(A),axis=1);return solve(A/w[:,None],b/w)
def main():
 path=R/'archive/expanded/Full_Bianchi_HyRec_PR04C0C1A_split_domain_boundary_v0_55/pr04c_z1100.csv'
 source=parse_original_hyrec_boundary_snapshot_csv(path);s=source.trajectory;I=np.arange(136,144);idx=I+2;active=np.r_[1,idx];x=s.source_solution;A=dense_original_hyrec_matrix(s);b=np.r_[s.sr,s.sv];x0=scaled(A,b)
 Q=np.zeros_like(A)
 for i in range(100,180):
  for j,r in [(i+3 if i!=139 else 1,s.Aup_s_inv[i]),(i+1 if i!=140 else 1,s.Adn_s_inv[i])]:
   if r:Q[j,i+2]+=r
 Q[141,1]=s.A2p_dn_s_inv;Q[142,1]=s.A2p_up_s_inv;np.fill_diagonal(Q,-Q.sum(0))
 off=Q.copy();np.fill_diagonal(off,0);assert off.min()>=0
 assert np.array_equal((off+A)[2:,2:]-np.diag(A.diagonal()[2:]),np.zeros((311,311)))
 QI=np.zeros_like(Q);QI[np.ix_(active,active)]=off[np.ix_(active,active)];np.fill_diagonal(QI,-QI.sum(0))
 assert np.count_nonzero(QI-np.diag(QI.diagonal()))==16
 g=s.Gamma_s_inv-s.Aup_s_inv-s.Adn_s_inv;At=s.Tvr.T.copy();At[139,1]+=s.A2p_dn_s_inv;At[140,1]+=s.A2p_up_s_inv
 assert g.min()>0
 Fatom=-At@x[:2]-g*x[2:];Fdiff=Q@x;Fint=QI@x;Fret=(Q-QI)@x;Fcoll=collision_edge_flux_per_H_s(s);Ft=transport_edge_flux_per_H_s(s)
 assert rel((Fatom+Fdiff[2:])[I],Fcoll[I])<1e-9 and rel(Fatom+Fdiff[2:],Fcoll)<1e-9
 # Stable local edge currents instead of large matrix row sums.
 J=np.zeros_like(Q);pairs=[]
 for i,j in zip(*np.where(np.triu(off+off.T,1)>0)):
  cur=math.fsum([off[j,i]*x[i],-off[i,j]*x[j]])
  J[j,i]=cur;J[i,j]=-cur;pairs.append((int(i),int(j),cur))
 assert len(pairs)==80 and rel(J.sum(1),Fdiff)<1e-10
 # Keep real 2p population separately: its proxy energy is not a radiation four-force.
 fullE=np.r_[0.,E21_EV,s.energy_eV]
 Ecenter=fullE-E21_EV
 edge_work=math.fsum((Ecenter[j]-Ecenter[i])*f for i,j,f in pairs)
 work_defect=abs(edge_work-math.fsum(Ecenter*J.sum(1)))
 restore=[]
 p0,op0,_=source_escape_factors(s.Dtau);L0=s.Gamma_s_inv*p0/op0
 for lam in [.01,.1,1.]:
  remove=lam*QI;gp=s.Gamma_s_inv+np.diag(remove)[2:]
  assert min(gp)>0
  tau=s.Dtau*gp/s.Gamma_s_inv;p1,op1,_=source_escape_factors(tau);L1=gp*p1/op1
  dl=np.zeros(311);dl[I]=L1[I]-L0[I]
  Ap=A+remove;Ap[2:,2:]+=np.diag(dl)
  bp=b+np.r_[np.zeros(2),s.x1s*dl*s.Dfplus]
  r=remove@x0+np.r_[np.zeros(2),dl*(x0[2:]-s.x1s*s.Dfplus)]
  restore_sol=scaled(Ap,bp+r);bare=scaled(Ap,bp)
  # Independent direct rebuild from new gamma and escape factors.
  rebuild=Ap.copy();rebuild[2+I,2+I]=gp[I]/op1[I]
  b2=bp.copy();b2[2+I]=gp[I]/op1[I]*s.x1s*p1[I]*s.Dfplus[I]
  matrix_rel=rel(Ap,rebuild);rhs_rel=rel(bp,b2)
  row=dict(lambda_removed=lam,restored_relative=rel(restore_sol,x0),unforced_relative=rel(bare,x0),matrix_rebuild_relative=matrix_rel,rhs_rebuild_relative=rhs_rel,escape_delta_max=float(max(abs(dl))),source_norm=float(np.linalg.norm(r)),restored_residual=float(np.max(abs(Ap@restore_sol-bp-r)/(abs(Ap)@abs(restore_sol)+abs(bp)+abs(r)+1e-300))))
  assert row['restored_relative']<1e-9 and matrix_rel<1e-10 and rhs_rel<1e-9,row
  restore.append(row)
 # Positive physical mapping to actual same-state BASS chart; fixed native frequencies.
 T=s.TM_eV_rescaled*e/k;Tr=s.TR_eV_rescaled*e/k;nHI=s.nH_cm3*1e6*s.x1s
 nu0=PCC.nu_abs;wid=PCC.nu_int*np.sqrt(2*k*T/PCC.M)/c
 net=CollisionNetwork.from_npz(R/'data/full_scalar_com_khw_v050.npz');bounds=net.state_intervals
 nu=s.frequency_Hz[I];xi=(nu-nu0)/wid
 def map_at(p):
  y=xi/np.sqrt(1+p);M=np.zeros((70,8));loc=[]
  for j,v in enumerate(y):
   hit=np.flatnonzero((bounds[:,0]<=v)&(v<=bounds[:,1]));assert len(hit),v;i=int(hit[0]);lo,hi=bounds[i];w=(v-lo)/(hi-lo);M[2*i:2*i+2,j]=[1-w,w];loc.append(i)
  return M,np.array(loc)
 P,loc=map_at(0.);dP=np.zeros_like(P)
 for j,i in enumerate(loc):
  w=-.5*xi[j]/np.diff(bounds[i])[0];dP[2*i:2*i+2,j]=[-w,w]
 v=Fatom[I];jvp=dP@v;ladder=[]
 for ep in [1e-3,1e-6,1e-9,1e-12]:
  plus,lp=map_at(ep);minus,lm=map_at(-ep)
  if not np.array_equal(lp,loc) or not np.array_equal(lm,loc):
   ladder.append(dict(eps=ep,status='TOPOLOGY_CHANGED'));continue
  direct=(plus@v-minus@v)/(2*ep)
  # exact finite chart delta via rationalized sqrt, no subtraction of two weights
  def dw(p):
   r=p/(np.sqrt(1+p)+1);return -xi*r/(1+r)
  dp=np.zeros_like(P)
  for j,i in enumerate(loc):
   w=(dw(ep)[j]-dw(-ep)[j])/(2*ep*np.diff(bounds[i])[0]);dp[2*i:2*i+2,j]=[-w,w]
  ladder.append(dict(eps=ep,status='SAME_TOPOLOGY',direct_relative=rel(direct,jvp),stable_relative=rel(dp@v,jvp)))
 xnodes=bounds.ravel();assert np.max(abs(xnodes@P-xi))<1e-12
 red,blue=sorted(source.boundaries,key=lambda q:q.interface_x)
 out=dict(source_sha=sha(path),source_module_sha=sha(R/'src/full_bianchi_hyrec/recoil/original_hyrec_physical_flux.py'),source_z=s.z,Tm=T,Tr=Tr,nHI_m3=nHI,nH_m3=s.nH_cm3*1e6,H=s.H_s_inv,
  atomic_diff_relative=rel((Fatom+Fdiff[2:])[I],Fcoll[I]),all_relative=rel(Fatom+Fdiff[2:],Fcoll),transport_relative=rel(Fcoll[I],Ft[I]),
  diffusion_proxy_number_defect=float(abs(math.fsum(J.sum(1)))/max(np.sum(abs(J)),1e-300)),edge_action_relative=rel(J.sum(1),Fdiff),
  atomic_interior=Fatom[I].tolist(),diffusion_interior=Fdiff[2+I].tolist(),internal_interior=Fint[idx].tolist(),retained_interior=Fret[idx].tolist(),centre_proxy_rate=float(Fdiff[1]),internal_centre_proxy_rate=float(Fint[1]),proxy_energy_eV_per_H_s=edge_work,proxy_energy_defect=work_defect,restore=restore,
  chart=dict(nu0_Hz=nu0,width_Hz=wid,loc=loc.tolist(),xi=xi.tolist(),ladder=ladder,centered_moment_error=float(max(abs(xnodes@P-xi)))),
  boundary=dict(red_Hz=red.interface_frequency_Hz,blue_Hz=blue.interface_frequency_Hz,red_flux=red.total_number_flux_per_H_s,blue_flux=blue.total_number_flux_per_H_s,red_occ=red.total_occupation,blue_occ=blue.total_occupation),scope='native signed departure decomposition and exact counterfactual escape reconstruction; no unique positive physical event or line-centre photon mass, no owner swap')
 assert any(r['status']=='SAME_TOPOLOGY' for r in ladder)
 np.savez_compressed(D/'OWNERS.npz',Q=Q,QI=QI,J=J,x=x,A=A,b=b,Fatom=Fatom,Fdiff=Fdiff,Fint=Fint,Fret=Fret,nu=s.frequency_Hz,total_occupation=s.Dfbar+s.blackbody_occupation,I=I,P=P,dP=dP,chart_nodes=nu0+wid*xnodes)
 assert np.min(s.Dfbar+s.blackbody_occupation)>0
 (D/'OWNERS.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n');print(json.dumps(out,indent=2))
if __name__=='__main__':main()
