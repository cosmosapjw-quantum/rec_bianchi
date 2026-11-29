"""Actual same-snapshot projected COM wing diffusion; keep native 2p and outer edges.
Nonlinear stationary departure equation with local escape recomputed. No full owner swap."""
from pathlib import Path
import sys,json,hashlib,math
import numpy as np
from scipy.linalg import solve
from scipy.optimize import root
from scipy.constants import h,k,c,e
D=Path(__file__).resolve().parent;R=D.parents[1];Y=D.parent/'r118c4ab_owner_decomposition';B=Path.home()/'worktrees/bass-r109-native-20261124/research/r118c4ab_chart_coupling';sys.path.insert(0,str(R/'src'))
from full_bianchi_hyrec.recoil.original_hyrec_physical_flux import *
from full_bianchi_hyrec.trajectory import full_2012_atomic_source as fs
from full_bianchi_hyrec.recoil.original_hyrec_native import E21_EV
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(x,y):return float(np.linalg.norm(x-y)/max(np.linalg.norm(y),1e-300))
def main():
 path=R/'archive/expanded/Full_Bianchi_HyRec_PR04C0C1A_split_domain_boundary_v0_55/pr04c_z1100.csv'
 s=parse_original_hyrec_boundary_snapshot_csv(path).trajectory;old=np.load(Y/'OWNERS.npz');source=B/'native_snapshot/INTEGRATED.npz';z=np.load(source)
 I=old['I'];ix=I+2;A=old['A'];b=old['b'];Q=old['Q'];xold=old['x'];x1=s.x1s
 assert np.array_equal(A,dense_original_hyrec_matrix(s)) and np.array_equal(xold,s.source_solution)
 L0=s.Tvv0_s_inv-s.Gamma_s_inv;bb=s.blackbody_occupation;nu=s.frequency_Hz;u0=float(z['nu0']);wid=float(z['dnu']);z0=float(z['z0']);T=float(z['temperature']);nh=s.nH_cm3*1e6
 # The original native source uses rounded LYA_FACT_CM3; distinguish CODATA flux.
 lya=fs.LYA_FACT_CM3*s.H_s_inv/(s.nH_cm3*x1);freq=(E21_EV+np.array([0.,fs.E32_EV,fs.E42_EV]))*e/h;lc=3*lya*x1*np.array([1.,1.664786871919931,1.953125]);lin=np.array([s.Dfplus_Lya,s.Dfplus_Lyb,0.]);lout=np.array([s.Dfminus_Lya,s.Dfminus_Lyb,s.Dfminus_Lyg])
 def line(x):
  oo=np.array([x[1]/(3*x1),x[0]/x1*np.exp(-fs.E32_EV/s.TR_eV_rescaled),x[0]/x1*np.exp(-fs.E42_EV/s.TR_eV_rescaled)])
  return lc*(oo-lin),oo
 Lsrc=s.sr.sum()-lc@lin
 def rec(x):return float(s.Beta@x[:2]-Lsrc)
 F0=L0*xold[2:]-s.sv;Fphysical=transport_edge_flux_per_H_s(s);fl,oo=line(xold);fr=lc*(lout-lin);codata=s.H_s_inv*8*np.pi*(freq/c)**3/nh*(lout-lin)
 lres=abs(rec(xold)+math.fsum(F0)+math.fsum(fl))/abs(rec(xold))
 assert np.array_equal(oo,lout) and rel(F0,Fphysical)<1e-10 and lres<1e-10
 # Only six internal wing edges (virtual-virtual); 2p and the two boundary edges unchanged.
 Qw=np.zeros_like(Q)
 for start in [136,140]:
  for i in range(start,start+3):
   j=i+1;Qw[i+2,j+2]=Q[i+2,j+2];Qw[j+2,i+2]=Q[j+2,i+2]
 np.fill_diagonal(Qw,-Qw.sum(0));assert np.count_nonzero(Qw-np.diag(Qw.diagonal()))==12 and not np.any(Qw[:2,:]) and not np.any(Qw[:,:2])
 exitw=-Qw.diagonal()[ix];xi=(nu[I]-u0)/wid;zr=np.exp(-h*wid*xi/(k*T))
 # Raw conductance projected into native wing interpolation space.
 rows=[];arr={};xscale=np.maximum(abs(xold),1e-24);rscale=abs(A)@xscale+abs(b)
 for n in [1,4,8]:
  xg=(z['bounds'][:,0,None]+np.diff(z['bounds'],axis=1)*np.arange(n+1)/n).ravel();N=len(xg);K=np.zeros((N,N))
  for (i,j),q in zip(z['pairs'],z['Q'+str(n)]):
   a=slice(i*(n+1),(i+1)*(n+1));d=slice(j*(n+1),(j+1)*(n+1));K[a,d]+=q
   if i!=j:K[d,a]+=q.T
  assert K.min()>=0 and rel(K,K.T)<1e-13;K=(K+K.T)/2
  W=np.zeros((8,N));Ksel=np.zeros_like(K)
  for ii in [0,4]:
   ids=np.flatnonzero((xg>=xi[ii])&(xg<=xi[ii+3]))
   for j in ids:
    i=min(ii+2,int(np.searchsorted(xi,xg[j],side='right')-1));assert ii<=i<=ii+2
    w=(xg[j]-xi[i])/(xi[i+1]-xi[i]);W[i,j]=1-w;W[i+1,j]=w
   Ksel[np.ix_(ids,ids)]=K[np.ix_(ids,ids)]
  C=W@Ksel@W.T/(nh*z0);C=(C+C.T)/2;np.fill_diagonal(C,0.)
  assert C.min()>=0 and np.array_equal(C,C.T) and np.all(C[:4,4:]==0)
  # Exact finite difference of Bose event action relative to Tr blackbody.
  B0=bb[I];rb=1/zr
  def com(v):
   d=v[ix]/x1;f=B0+d
   # F(f)-F(B): C_ij[ rb_j (d_j + B_i d_j + B_j d_i + d_i d_j)
   #                        - rb_i(d_i + B_i d_j + B_j d_i + d_i d_j)]
   prod=B0[:,None]*d[None,:]+d[:,None]*B0[None,:]+d[:,None]*d[None,:]
   J=C*(rb[None,:]*(d[None,:]+prod)-rb[:,None]*(d[:,None]+prod))
   F=J.sum(1)
   Jfull=C*(rb[None,:]*f[None,:]*(1+f[:,None])-rb[:,None]*f[:,None]*(1+f[None,:]))
   loss=np.sum(C*(rb[:,None]*(1+f[None,:])-rb[None,:]*f[None,:]),axis=1)/x1
   Jac=C*(rb[None,:]*(1+f[:,None])-rb[:,None]*f[:,None])/x1;np.fill_diagonal(Jac,-loss)
   dloss=C*(rb[:,None]-rb[None,:])/x1**2
   return F,loss,Jac,dloss,Jfull.sum(1),f
  def residual(y,lam,analytic=True):
   v=y*xscale
   F,loss,J,Dl,full,f=com(v)
   gamma=s.Gamma_s_inv[I]+lam*(loss-exitw)
   assert gamma.min()>0 and loss.min()>=0
   tau=s.Dtau[I]*gamma/s.Gamma_s_inv[I];P=-np.expm1(-tau)/tau;om=1-P
   L=gamma*P/om;dl=L-L0[I] if lam else np.zeros(8)
   AP=A+lam*Qw;AP[ix,ix]+=dl
   bv=b.copy();bv[ix]+=x1*dl*s.Dfplus[I]
   rr=AP@v-bv;rr[ix]-=lam*F
   if not analytic:return rr/rscale
   dL=(np.exp(-tau)-P**2)/om**2
   Jm=AP.copy();Jm[np.ix_(ix,ix)]+=lam*((v[ix]-x1*s.Dfplus[I])[:,None]*dL[:,None]*Dl-J)
   return rr/rscale,Jm*xscale[None,:]/rscale[:,None],(F,loss,full,f,L,bv,AP)
  yy=solve(A/np.max(abs(A),axis=1)[:,None],b/np.max(abs(A),axis=1))/xscale
  hist=[]
  for lam in [0.,1e-6,1e-4,.01,.1,.5,1.]:
   sol=root(lambda y:residual(y,lam)[0],yy,jac=lambda y:residual(y,lam)[1],method='hybr',options={'xtol':1e-11})
   rr,Jm,extra=residual(sol.x,lam);F,loss,full,f,L,bv,AP=extra;v=sol.x*xscale;norm=float(max(abs(rr)));admit=norm<2e-10 and np.min(bb+v[2:]/x1)>0
   hist.append(dict(lam=lam,solver_success=bool(sol.success),admitted=bool(admit),residual=norm,min_total_occ=float(np.min(bb+v[2:]/x1)),nfev=int(sol.nfev),njev=int(sol.njev),gamma_ratio=float(np.max(loss/np.maximum(exitw,1e-300))),native_relative=rel(v,xold)))
   if not admit:break
   yy=sol.x
  # Report final admitted state or failure explicitly; no forcing to native.
  lam=hist[-1]['lam'];v=yy*xscale;rr,Jm,extra=residual(yy,lam);F,loss,full,f,L,bv,AP=extra
  if not hist[-1]['admitted']:raise RuntimeError(hist)
  FF=L0*v[2:]-s.sv;FF[I]=L*v[ix]-bv[ix]
  fl,oo=line(v);rc=rec(v);budget=abs(rc+math.fsum(FF)+math.fsum(fl))/max(abs(rc),1e-300)
  # independent central derivative of the complete residual in normalized coordinates
  dirs=np.random.default_rng(22).normal(size=(3,len(yy)));dirs/=np.linalg.norm(dirs,axis=1)[:,None];ladder=[]
  for ep in [1e-3,1e-5,1e-7]:
   errs=[]
   for d in dirs:
    fd=(residual(yy+ep*d,lam,False)-residual(yy-ep*d,lam,False))/(2*ep);errs.append(rel(fd,Jm@d))
   ladder.append(dict(eps=ep,relative=max(errs)))
  assert budget<1e-8 and abs(math.fsum(F))<1e-12*max(np.sum(abs(F)),1e-300) and ladder[1]['relative']<1e-6
  row=dict(n=n,nodes=N,selected_conductance=float(Ksel.sum()/K.sum()),projection_column_error=float(np.max(abs(W.sum(0)[W.sum(0)>0]-1))),hist=hist,final_lambda=lam,source_relative=rel(F,(Qw@v)[ix]),recombination_per_H_s=rc,recombination_change_relative=(rc-rec(xold))/abs(rec(xold)),line_Lya_per_H_s=float(fl[0]),virtual_sum=float(math.fsum(FF)),line_sum=float(math.fsum(fl)),physical_source_balance=budget,departure_com_N=float(math.fsum(F)),departure_com_E_eV_H_s=float(h*wid/e*(xi@F)),full_com_E_eV_H_s=float(h*wid/e*(xi@full)),JVP=ladder)
  rows.append(row);arr[f'{n}_solution']=v;arr[f'{n}_C']=C;arr[f'{n}_F']=F;arr[f'{n}_gamma']=loss;arr[f'{n}_L']=L;arr[f'{n}_jac']=Jm;arr[f'{n}_W']=W;arr[f'{n}_virtual_flux']=FF
  print(json.dumps(row),flush=True)
 out=dict(rows=rows,native=dict(z=s.z,source_recombination=rec(xold),archived_recombination=s.dxHIIdlna*s.H_s_inv,virtual_line_balance=lres,virtual_source_parity=rel(F0,Fphysical),line_current=fr.tolist(),line_CODATA_relative=rel(codata,fr),line_frequency_Hz=freq.tolist(),retained_centre=True),source_sha=sha(path),kernel_sha=sha(source),owner_sha=sha(Y/'OWNERS.npz'),scope='frozen actual snapshot, restricted wing-only projected scalar K, departure source relative to Tr blackbody, self-consistent local escape; native 2p and outer edges retained; no full physical line-centre event or autonomous history')
 (D/'WING.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n');np.savez_compressed(D/'WING.npz',**arr)
if __name__=='__main__':main()
