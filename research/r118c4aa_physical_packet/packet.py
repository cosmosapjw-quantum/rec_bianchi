"""Physical native spike flux -> positive COM nodal packet, NOT proxy x_b -> cells."""
from pathlib import Path
import sys,json,hashlib,math
import numpy as np
from scipy.constants import h,c
from scipy.linalg import solve
from numpy.polynomial.legendre import leggauss
D=Path(__file__).resolve().parent;R=D.parents[1];sys.path.insert(0,str(R/'src'))
from full_bianchi_hyrec.recoil.original_hyrec_physical_flux import *
from full_bianchi_hyrec.recoil.split_domain_exchange import packet_from_original_hyrec_boundary_sample
from full_bianchi_hyrec.recoil.nonlinear_bose_runtime import CollisionNetwork
from full_bianchi_hyrec.recoil.coupled_interface import FarBoundaryAdapter
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def norm(v):return float(np.linalg.norm(v))
def rel(v,r):return norm(v-r)/max(norm(r),1e-300)
def scaled(A,b):
 s=np.max(abs(A),axis=1);return solve(A/s[:,None],b/s)
def main():
 path=R/'archive/expanded/Full_Bianchi_HyRec_PR04C0C1A_split_domain_boundary_v0_55/pr04c_z1100.csv'
 src=parse_original_hyrec_boundary_snapshot_csv(path);s=src.trajectory;I=np.arange(136,144);net=CollisionNetwork.from_npz(R/'data/full_scalar_com_khw_v050.npz')
 red,blue=sorted(src.boundaries,key=lambda q:q.interface_x);center=(red.interface_frequency_Hz+blue.interface_frequency_Hz)/2;dnu=(blue.interface_frequency_Hz-red.interface_frequency_Hz)/42.5
 bounds=net.state_intervals;nodes=(center+dnu*bounds).ravel();nodes[2*int(np.argmin(bounds[:,0]))]=red.interface_frequency_Hz;nodes[2*int(np.argmax(bounds[:,1]))+1]=blue.interface_frequency_Hz
 nu=s.frequency_Hz[I];F=transport_edge_flux_per_H_s(s)[I];F2=structural_edge_flux_per_H_s(s)[I];F3=collision_edge_flux_per_H_s(s)[I]
 assert rel(F,F2)<1e-10 and rel(F,F3)<1e-10
 P=np.zeros((70,8));cells=[];spread=[]
 for j,v in enumerate(nu):
  cell=np.flatnonzero((nodes[::2]<=v)&(v<=nodes[1::2]));assert len(cell)>0;i=int(cell[0]);a,b=nodes[2*i:2*i+2];w=(v-a)/(b-a);P[2*i:2*i+2,j]=[1-w,w];cells.append(str(net.state_labels[i]));spread.append(float((v-a)*(b-v)))
 assert P.min()>=0 and np.max(abs(P.sum(0)-1))<1e-14
 # Accurate centered energy identity; full absolute energy identity separately.
 x=(nodes-center)/dnu;y=(nu-center)/dnu;centererr=float(np.max(abs(x@P-y)));assert centererr<1e-10
 assert np.max(abs((nodes@P)/nu-1))<1e-15
 # Source-owned incoming -> actual native linear system, exact source branch.
 A=dense_original_hyrec_matrix(s);b=np.r_[s.sr,s.sv];base=scaled(A,b);p=source_escape_factors(s.Dtau)[0];coef=s.Tvv[0]*s.x1s*p;sv_err=rel(coef*s.Dfplus,s.sv)
 assert sv_err<1e-10,sv_err
 # Actual incoming amplitude shape, signed alternating direction; source coefficients frozen.
 dI=np.zeros(311);dI[I]=s.Dfplus[I]*np.where(np.arange(8)%2==0,1.,-1.)
 db=np.r_[np.zeros(2),coef*dI];dx=scaled(A,db);eq0=reconstruct_equilibrium_distortion(s,base);deq=reconstruct_equilibrium_distortion(s,dx);dF=edge_flux_jvp(s,dI,deq,source_branch=True)[I];dmap=P@dF
 baseF=transport_edge_flux_per_H_s(s,incoming=s.Dfplus,outgoing=outgoing_distortion(s.Dfplus,eq0,s.Dtau,source_branch=True))[I]
 ladder=[]
 for ep in [1e-3,1e-6,1e-9,1e-12]:
  z=scaled(A,b+ep*db);eq=reconstruct_equilibrium_distortion(s,z);inc=s.Dfplus+ep*dI;f=transport_edge_flux_per_H_s(s,incoming=inc,outgoing=outgoing_distortion(inc,eq,s.Dtau,source_branch=True))[I]
  # Increment solve avoids subtracting large solutions. Compare against independent direct finite differences where resolvable.
  d=scaled(A,ep*db);df=edge_flux_jvp(s,ep*dI,reconstruct_equilibrium_distortion(s,d),source_branch=True)[I]
  ladder.append(dict(eps=ep,direct_relative=rel(P@(f-baseF)/ep,dmap),increment_relative=rel(P@df/ep,dmap),linear_res=float(np.max(abs(A@d-ep*db)/(abs(A)@abs(d)+abs(ep*db)+1e-300)))))
 # Actual BASS angular grid is used as a controlled ray distribution, not source anisotropy.
 B=Path.home()/'worktrees/bass-r109-native-20261124/research/r118c4t_owner_spin/OWNER.npz';r=np.load(B);n=r['n'];w=r['w'];n=n/np.linalg.norm(n,axis=1)[:,None];w=w/w.sum()
 cases=[]
 for label,ww in [('isotropic',w),('controlled_dipole',w*(1+.4*n[:,0]))]:
  ww=ww/ww.sum();F0=F[:,None]*ww;M=P@F0
  n0=np.sum(F0,axis=0);n1=M.sum(axis=0);e0=h*(nu@F0);e1=h*(nodes@M);p0=(e0[:,None]*n/c).sum(axis=0);p1=(e1[:,None]*n/c).sum(axis=0)
  # Opposite source-ledger signs; no interpretation as a new atomic recoil event.
  cases.append(dict(case=label,number_rel=rel(n1,n0),energy_rel=rel(e1,e0),momentum_scaled_abs=float(norm(p1-p0)/max(abs(e0).sum()/c,1e-300)),total_number_per_H_s=float(n0.sum()),total_energy_W_per_H=float(e0.sum()),min_packet=float(M.min())))
  assert max(cases[-1][k] for k in ['number_rel','energy_rel','momentum_scaled_abs'])<1e-13
 # Signed incoming derivative can be split into nonnegative plus/minus packets without loss of the linear map.
 pp=P@np.maximum(dF,0);mm=P@np.maximum(-dF,0);assert rel(pp-mm,dmap)<1e-13
 adapt=FarBoundaryAdapter.from_network(net);pack=[]
 for q in [red,blue]:
  v=packet_from_original_hyrec_boundary_sample(q,source_snapshot_z=s.z);cell=adapt.for_side(v.side);j=2*cell.index+int(q.side=='blue');assert nodes[j]==q.interface_frequency_Hz
  N=v.total_number_flux_per_H_s;E=v.photon_energy_flux_W_per_H;sg=1 if q.side=='blue' else -1
  delta=np.zeros(70);delta[j]=sg*N;err=abs(h*(nodes@delta)-sg*E)/abs(E);old_centroid_rel=abs(cell.centroid_frequency_Hz/q.interface_frequency_Hz-1)
  pack.append(dict(side=q.side,node=int(j),number=N,energy=E,distortion=v.distortion_number_flux_per_H_s,number_ledger=float(delta.sum()-sg*N),energy_relative=float(err),old_centroid_relative=float(old_centroid_rel),atom_source=0.))
  assert err<1e-14
 out=dict(source_sha=sha(path),network_sha=sha(R/'data/full_scalar_com_khw_v050.npz'),angular_sha=sha(B),source_z=s.z,indices=I.tolist(),cells=cells,center_Hz=center,dnu_Hz=dnu,centered_moment_max_abs=centererr,variance_added_Hz2=spread,transport_structural_rel=rel(F,F2),transport_collision_rel=rel(F,F3),source_rhs_parity=sv_err,baseline_replay_rel=rel(baseF,F),cases=cases,boundary_packets=pack,jvp_ladder=ladder,scope='physical source net flux and true boundary packets mapped to distinct per-cell COM endpoints on exact native source frequency chart; not unique native edge decomposition or physical COM residual owner swap')
 (D/'PACKET.json').write_text(json.dumps(out,indent=2)+'\n');np.savez_compressed(D/'PACKET.npz',P=P,nu=nu,nodes=nodes,F=F,dF=dF,dmap=dmap,source_solution=base,dx=dx,dI=dI);print(json.dumps(out,indent=2))
if __name__=='__main__':main()
