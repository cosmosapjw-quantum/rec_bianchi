"""Source-identified actual KHW event projection and centre-support ablation.
Centre is an algebraic occupation proxy, not a photon population.
"""
from pathlib import Path
import sys,json,hashlib,math
import numpy as np
from scipy.linalg import solve
from scipy.constants import h,k,c,e
D=Path(__file__).resolve().parent;R=D.parents[1];Y=D.parent/'r118c4ab_owner_decomposition';B=Path.home()/'worktrees/bass-r109-native-20261124/research/r118c4ab_chart_coupling';sys.path.insert(0,str(R/'src'))
from full_bianchi_hyrec.recoil.original_hyrec_physical_flux import *
from full_bianchi_hyrec.trajectory import full_2012_atomic_source as fs
from full_bianchi_hyrec.recoil.original_hyrec_native import E21_EV
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(x,y):return float(np.linalg.norm(x-y)/max(np.linalg.norm(y),1e-300))
def proj(x,K,target,groups,kind):
 M=np.zeros((len(target),len(x)));sel=np.zeros_like(K)
 for group in groups:
  q=target[group];ids=np.flatnonzero((x>=q[0])&(x<=q[-1]));sel[np.ix_(ids,ids)]=K[np.ix_(ids,ids)]
  for i in ids:
   j=min(len(q)-2,int(np.searchsorted(q,x[i],side='right')-1));w=(x[i]-q[j])/(q[j+1]-q[j]);M[group[j],i]=1-w;M[group[j+1],i]=w
 active=M.sum(0)>0;assert np.max(abs(M.sum(0)[active]-1))<1e-14 and np.max(abs(target@M[:,active]-x[active]))<1e-12
 if kind=='independent':P=M@sel@M.T
 else:
  # Monotone quantile coupling: exact two marginal distributions, min squared jump.
  i,j=np.nonzero(sel);a=M[:,i];b=M[:,j];loA=np.cumsum(a,axis=0)-a;hiA=loA+a;loB=np.cumsum(b,axis=0)-b;hiB=loB+b;P=np.zeros((len(target),len(target)))
  for l in range(len(target)):
   for m in range(len(target)):
    w=np.maximum(0.,np.minimum(hiA[l],hiB[m])-np.maximum(loA[l],loB[m]));P[l,m]=np.dot(sel[i,j],w)
 P=(P+P.T)/2;assert P.min()>=0
 mass=sel.sum();marg=rel(P.sum(1),M@sel.sum(1));assert marg<1e-12
 original=float(np.sum(sel*(x[:,None]-x[None,:])**2));new=float(np.sum(P*(target[:,None]-target[None,:])**2))
 assert new>=original*(1-1e-12)
 return P,dict(selected_fraction=float(mass/K.sum()),marginal_relative=marg,jump2_original=original,jump2_projected=new,jump2_ratio=new/max(original,1e-300),projected_self_fraction=float(np.trace(P)/P.sum()))
def main():
 path=R/'archive/expanded/Full_Bianchi_HyRec_PR04C0C1A_split_domain_boundary_v0_55/pr04c_z1100.csv';s=parse_original_hyrec_boundary_snapshot_csv(path).trajectory;old=np.load(Y/'OWNERS.npz');source=B/'native_snapshot/INTEGRATED.npz';z=np.load(source)
 A=old['A'];b=old['b'];Q=old['Q'];xold=old['x'];x1=s.x1s;assert np.array_equal(A,dense_original_hyrec_matrix(s))
 L0=s.Tvv0_s_inv-s.Gamma_s_inv;bb=s.blackbody_occupation;nu=s.frequency_Hz;nu0,wid,z0,T=map(float,[z['nu0'],z['dnu'],z['z0'],z['temperature']]);nh=s.nH_cm3*1e6
 nc=E21_EV*e/h;bc=1/np.expm1(E21_EV/s.TR_eV_rescaled)
 lya=fs.LYA_FACT_CM3*s.H_s_inv/(s.nH_cm3*x1);lc=3*lya*x1*np.array([1.,1.664786871919931,1.953125]);lin=np.array([s.Dfplus_Lya,s.Dfplus_Lyb,0.]);Lsrc=s.sr.sum()-lc@lin
 def rec(v):return float(s.Beta@v[:2]-Lsrc)
 def line(v):return lc*(np.array([v[1]/(3*x1),v[0]/x1*np.exp(-fs.E32_EV/s.TR_eV_rescaled),v[0]/x1*np.exp(-fs.E42_EV/s.TR_eV_rescaled)])-lin)
 xscale=np.maximum(abs(xold),1e-24);rscale=abs(A)@xscale+abs(b);x0=solve(A/rscale[:,None]*xscale[None,:],b/rscale)
 rows=[];arrays={}
 for n in [1,4,8]:
  x=(z['bounds'][:,0,None]+np.diff(z['bounds'],axis=1)*np.arange(n+1)/n).ravel();N=len(x);K=np.zeros((N,N))
  for (i,j),v in zip(z['pairs'],z['Q'+str(n)]):
   a=slice(i*(n+1),(i+1)*(n+1));b0=slice(j*(n+1),(j+1)*(n+1));K[a,b0]+=v
   if i!=j:K[b0,a]+=v.T
  K=(K+K.T)/2
  for support in ['wing','centre','full']:
   I=np.arange(136,144) if support!='full' else np.arange(135,145)
   vi=I+2;idx=np.r_[vi[:len(I)//2],1,vi[len(I)//2:]] if support!='wing' else vi
   fq=np.array([nc if j==1 else nu[j-2] for j in idx]);xx=(fq-nu0)/wid;assert np.all(np.diff(xx)>0)
   deg=np.where(idx==1,3.,1.);B0=np.array([bc if j==1 else bb[j-2] for j in idx]);rb=np.exp(h*(fq-nu0)/(k*T))
   grp=[np.arange(4),np.arange(4,8)] if support=='wing' else [np.arange(len(idx))]
   Qw=np.zeros_like(Q)
   for q in grp:
    ii=idx[q];Qw[np.ix_(ii,ii)]=Q[np.ix_(ii,ii)]
   np.fill_diagonal(Qw,0.);np.fill_diagonal(Qw,-Qw.sum(0))
   virt=np.flatnonzero(idx!=1);vix=idx[virt];I0=vix-2;exitw=-Qw.diagonal()[vix]
   for mode in ['independent','quantile']:
    P,meta=proj(x,K,xx,grp,mode);C=P/(nh*z0);np.fill_diagonal(C,0.)
    for ablation in (['departure','fullBB','fixed_escape','zero_com','restore_native'] if n==8 and support=='full' and mode=='quantile' else ['departure']):
     G=C.copy()
     if ablation=='zero_com':G.fill(0.)
     def action(v):
      d=v[idx]/(x1*deg);f=B0+d;prod=B0[:,None]*d[None,:]+d[:,None]*B0[None,:]+d[:,None]*d[None,:]
      F=(G*(rb[None,:]*(d[None,:]+prod)-rb[:,None]*(d[:,None]+prod))).sum(1)
      full=(G*(rb[None,:]*f[None,:]*(1+f[:,None])-rb[:,None]*f[:,None]*(1+f[None,:]))).sum(1)
      loss=np.sum(G*(rb[:,None]*(1+f[None,:])-rb[None,:]*f[None,:]),axis=1)/(x1*deg)
      J=G*(rb[None,:]*(1+f[:,None])-rb[:,None]*f[:,None])/(x1*deg[None,:]);np.fill_diagonal(J,-loss)
      dl=G*(rb[:,None]-rb[None,:])/(x1*x1*deg[:,None]*deg[None,:])
      if ablation=='restore_native':
       F=(Qw@v)[idx];J=Qw[np.ix_(idx,idx)];loss=-J.diagonal();dl=np.zeros_like(J);full=F
      return (full if ablation=='fullBB' else F),loss,J,dl,f,full
     def residual(y,lam):
      v=y*xscale;F,loss,J,Dl,f,full=action(v);gamma=s.Gamma_s_inv[I0]+lam*(loss[virt]-exitw)
      if min(gamma)<=0 or min(loss)<0:raise ValueError('gamma domain')
      tau=s.Dtau[I0]*gamma/s.Gamma_s_inv[I0];p=-np.expm1(-tau)/tau;om=1-p;L=gamma*p/om;dL=(np.exp(-tau)-p*p)/om**2
      dl=L-L0[I0] if lam else np.zeros(len(virt))
      if ablation in ['fixed_escape','restore_native']:dl[:]=0;dL[:]=0;L=L0[I0]
      AP=A+lam*Qw;AP[vix,vix]+=dl;bv=b.copy();bv[vix]+=x1*dl*s.Dfplus[I0]
      rr=AP@v-bv;rr[idx]-=lam*F
      JM=AP.copy();JM[np.ix_(idx,idx)]-=lam*J;JM[np.ix_(vix,idx)]+=lam*(v[vix]-x1*s.Dfplus[I0])[:,None]*dL[:,None]*Dl[virt]
      return rr/rscale,JM*xscale[None,:]/rscale[:,None],(F,loss,L,bv,f,full)
     y=x0.copy();trace=[]
     for lam in [0.,.01,.1,.5,1.]:
      for it in range(12):
       r,j,extra=residual(y,lam);err=max(abs(r))
       if err<5e-13:break
       step=solve(j,-r,check_finite=False);ok=False
       for alpha in [.999999999999, .5,.25,.125,.0625]:
        y1=y+alpha*step
        if np.min(bb+y1[2:]*xscale[2:]/x1)<=0:continue
        r1,_,_=residual(y1,lam)
        if max(abs(r1))<err:y=y1;ok=True;break
       if not ok:break
      rr,j,extra=residual(y,lam);admit=max(abs(rr))<5e-12 and np.min(bb+y[2:]*xscale[2:]/x1)>0
      trace.append(dict(lam=lam,residual=float(max(abs(rr))),iterations=it+1,admit=bool(admit)))
      if not admit:break
     F,loss,L,bv,f,full=extra;v=y*xscale;FF=L0*v[2:]-s.sv;FF[I0]=L*v[vix]-bv[vix];budget=abs(rec(v)+math.fsum(FF)+math.fsum(line(v)))/max(abs(rec(v)),1e-300)
     row=dict(n=n,support=support,mode=mode,ablation=ablation,meta=meta,trace=trace,rate=rec(v),change=(rec(v)-rec(xold))/abs(rec(xold)),balance=budget,source_sum=float(math.fsum(F)),source_gross=float(np.sum(abs(F))),native_action_relative=rel(F,(Qw@v)[idx]),loss_ratio=(loss[virt]/np.maximum(exitw,1e-300)).tolist(),line_current=line(v).tolist(),energy_eV_H_s=float(h*wid/e*(xx@F)),full_energy_eV_H_s=float(h*wid/e*(xx@full)),min_total=float(min(f)))
     assert trace[-1]['admit'] and budget<1e-8 and abs(row['source_sum'])<1e-11*max(row['source_gross'],1e-300)
     key=f'{n}_{support}_{mode}_{ablation}';arrays[key+'_C']=G;arrays[key+'_v']=v;arrays[key+'_F']=F;arrays[key+'_coords']=xx;arrays[key+'_idx']=idx;rows.append(row);print(key,meta['jump2_ratio'],row['change'],row['balance'],flush=True)
 out=dict(rows=rows,source_sha=sha(path),kernel_sha=sha(source),owner_sha=sha(Y/'OWNERS.npz'),native_rate=rec(xold),scope='actual stationary snapshot; quantile correlated event deposition of represented Q arrays, centre algebraic proxy, no physical rate fitting or full owner admission')
 (D/'EVENTS.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n');np.savez_compressed(D/'EVENTS.npz',**arrays)
if __name__=='__main__':main()
