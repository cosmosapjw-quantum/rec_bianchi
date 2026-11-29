"""Actual original-HyRec v075 point-spike block. Algebraic owner split, no COM replacement."""
from pathlib import Path
import sys,hashlib,json,time
import numpy as np
from scipy.linalg import solve
D=Path(__file__).resolve().parent;R=D.parents[1];sys.path.insert(0,str(R/'src'))
from full_bianchi_hyrec.recoil.original_hyrec_physical_flux import parse_original_hyrec_boundary_snapshot_csv,dense_original_hyrec_matrix,structured_schur_solution
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(x,y):return float(np.linalg.norm(x-y)/max(np.linalg.norm(y),1e-300))
def scaled(A,b):
 s=np.max(abs(A),axis=1);assert np.all(s>0);return solve(A/s[:,None],b/s if b.ndim==1 else b/s[:,None])
def split(A,b,drop):
 n=len(A);keep=np.setdiff1d(np.arange(n),drop);M=A[np.ix_(keep,keep)];N=A[np.ix_(keep,drop)];K=A[np.ix_(drop,keep)];L=A[np.ix_(drop,drop)]
 Z=scaled(L,K);q=scaled(L,b[drop]);S=M-N@Z;r=b[keep]-N@q;v=scaled(S,r);x=np.zeros(n);x[keep]=v;x[drop]=q-Z@v;return x,S,r
def main():
 p=R/'archive/expanded/Full_Bianchi_HyRec_PR04C0C1A_split_domain_boundary_v0_55/pr04c_z1100.csv'
 s=parse_original_hyrec_boundary_snapshot_csv(p).trajectory;A=dense_original_hyrec_matrix(s);b=np.r_[s.sr,s.sv];x=scaled(A,b);I=np.arange(136,144)+2;E=np.setdiff1d(np.arange(len(A)),I)
 z,S,r=split(A,b,I);zz,S2,r2=split(A,b,E);ref=structured_schur_solution(s);rows=[]
 for j,k in [(135,136),(143,144)]:
  i,l=j+2,k+2;assert A[i,l]<0 and A[l,i]<0
  # Negative off-diagonal coefficients are transfer terms in this algebraic system.
  f=-A[l,i]*x[i]+A[i,l]*x[l];energy=(s.energy_eV[k]-s.energy_eV[j])*f
  rows.append(dict(left=j,right=k,rate_forward=float(-A[l,i]),rate_reverse=float(-A[i,l]),signed_proxy_transfer_s=float(f),signed_proxy_energy_eV_s=float(energy),opposite_transfer_defect=float((-f)+f)))
 # Perturb actual cross-edge off-diagonal and paired diagonal to retain column sum.
 dA=np.zeros_like(A)
 for j,k in [(135,136),(143,144)]:
  i,l=j+2,k+2
  for u,v in [(i,l),(l,i)]:
   dA[u,v]=A[u,v];dA[v,v]-=A[u,v]
 rhs=-dA@x;dx=scaled(A,rhs);dsp=split(A,rhs,I)[0];diff=[]
 for e in [1e-3,1e-5,1e-7,1e-9,1e-12]:
  Ap=A+e*dA;direct=scaled(Ap,b);increment=scaled(Ap,-e*dA@x);incrsplit=split(Ap,-e*dA@x,I)[0]
  diff.append(dict(eps=e,fd_rel=rel((direct-x)/e,dx),increment_rel=rel(increment/e,dx),split_increment_rel=rel(incrsplit,increment),residual=float(np.max(abs(Ap@increment+e*dA@x)/(abs(Ap)@abs(increment)+abs(e*dA@x)+1e-300)))))
 def res(y):return float(np.max(abs(A@y-b)/(abs(A)@abs(y)+abs(b)+1e-300)))
 o=dict(source=str(p.relative_to(R)),source_sha=sha(p),source_matrix_sha=sha(R/'src/full_bianchi_hyrec/recoil/original_hyrec_physical_flux.py'),shape=list(A.shape),inside=I.tolist(),exterior_shape=list(S.shape),interior_shape=list(S2.shape),source_z=float(s.z),Tm_K=float(s.TM_eV_rescaled/8.617343e-5),direct_residual=res(x),exterior_residual=res(z),interior_residual=res(zz),exterior_rel=rel(z,x),interior_rel=rel(zz,x),source_structured_rel=rel(ref,x),archived_solution_rel=rel(x,np.r_[s.xr,s.xv]),jvp_split_rel=rel(dsp,dx),cross_edges=rows,ladder=diff,scope='canonical algebraic native point proxy only, no physical COM photon mapping or owner swap; interior/exterior exact block elimination')
 assert max(o['exterior_rel'],o['interior_rel'],o['source_structured_rel'],o['jvp_split_rel'])<1e-8 and max(res(x),res(z),res(zz))<1e-8
 np.savez_compressed(D/'SPLIT.npz',A=A,b=b,x=x,exterior=z,interior=zz,S=S,S2=S2,dx=dx,dA=dA)
 (D/'SPLIT.json').write_text(json.dumps(o,indent=2)+'\n');print(json.dumps(o,indent=2))
if __name__=='__main__':main()
