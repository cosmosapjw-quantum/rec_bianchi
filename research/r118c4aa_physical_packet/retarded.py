"""Temperature-dependent width-2 diffusion in the actual weak retarded owner."""
from pathlib import Path
import sys,json,hashlib,time,importlib.util
import numpy as np
from scipy.optimize import linprog,nnls,brentq
from scipy.linalg import solve_banded
from dataclasses import replace
from thermal import Moments,KB as kB,EV as ev
from copy import copy
from types import SimpleNamespace
from scipy.interpolate import CubicSpline
from numpy.polynomial.legendre import leggauss
D=Path(__file__).resolve().parent;P=D.parent;S=P/'r118c4s_wide_atomic';Q0=P/'r118c4q_full_gas_diffusion'
# Source imports from prior exact finite runner, no changes to source files.
sys.path.insert(0,str(P/'r118c4t_paired_wide'));from full import context,p,Map,L,mass,reconstruct
from full_bianchi_hyrec.trajectory import full_2012_atomic_source as fs
from full_bianchi_hyrec.recoil import original_hyrec_native as nd
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(a,b):return float(np.linalg.norm(a-b)/max(np.linalg.norm(b),1e-300))
ns=dict(vars(fs));exec(compile((S/'generated.py').read_text(),str(S/'generated.py'),'exec'),ns);populate=ns['populate_wide']
class Graph:
 def __init__(self,c):
  self.tab=np.column_stack((c.tab.energy_eV,c.tab.integrated_rates_s_inv.T));self.e=np.insert(self.tab[100:180,0],40,nd.E21_EV);self.ids=np.r_[np.arange(40),np.arange(41,81)];self.stats=[];self.cache={}
  self.edges={};self.M={}
  for width in [1,2]:
   edge=np.array([(i,j) for i in range(81) for j in range(i+1,min(81,i+width+1))]);M=np.zeros((81,len(edge)));M[edge[:,0],np.arange(len(edge))]=1;M[edge[:,1],np.arange(len(edge))]=1;self.edges[width]=edge;self.M[width]=M[self.ids]
 def graph(self,T,kind):
  key=(float(T),kind)
  if key in self.cache:return self.cache[key]
  pi=np.exp(-(self.e-self.e[40])/(T*nd.K_B_EV_K));pi[40]*=3;pi/=pi.sum();b=pi[self.ids]*(nd.E21_EV**2*2*T*nd.K_B_EV_K/nd.M_H_EV_C2)*self.tab[100:180,1]
  try:
   rates=nd.populate_original_hyrec_diffusion(self.tab,T);net=nd.build_native_diffusion_network(rates);perm=np.r_[np.arange(40),80,np.arange(40,80)];Q=net.generator_s_inv[np.ix_(perm,perm)];width=1;edge=self.edges[1];ii,jj=edge.T;g=Q[jj,ii]*pi[ii]*(self.e[jj]-self.e[ii])**2;branch='native'
   if kind=='wide' and np.max(abs(self.M[1]@g/b-1))>1e-12:raise FloatingPointError('native clipping exceeds exact budget tolerance')
  except FloatingPointError:
   width=2 if kind=='wide' else 1;edge=self.edges[width];M=self.M[width];scale=np.array([min(b[M[:,j]>0]) for j in range(len(edge))]);A=M*scale[None,:]/b[:,None]
   if width==2:
    near=edge[:,1]-edge[:,0]==1;long=~near;M1=M[:,near];ld=np.longdouble
    Mi=np.rint(np.linalg.inv(M1)).astype(ld);assert np.array_equal(M1@Mi,np.eye(80))
    bb=b.astype(ld);g0=Mi@bb;sc0=scale[near].astype(ld);U=Mi@M[:,long].astype(ld);sc=scale[long].astype(ld)
    margin=float(np.min(g0/sc0));floor=min(1e-6,max(1e-9,-.1*margin))
    r=linprog(np.asarray(sc/b.sum(),float),A_ub=np.asarray(U*sc[None,:]/sc0[:,None],float),b_ub=np.asarray(g0/sc0-floor,float),bounds=(0,None),method='highs',options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9});assert r.success,(T,r.message)
    t=np.asarray(r.x,ld)*sc;g=np.zeros(len(edge),ld);g[long]=t;g[near]=g0-U@t
    assert np.min(g)>=0 and np.max(abs(M.astype(ld)@g/bb-1))<1e-11
    g=np.asarray(g,float);branch='width2_multi'

   else:
    g=nnls(A,np.ones(80),maxiter=2000)[0]*scale;branch='nnls'
   ii,jj=edge.T;co=g/(self.e[jj]-self.e[ii])**2;Q=np.zeros((81,81));Q[jj,ii]=co/pi[ii];Q[ii,jj]=co/pi[jj];np.fill_diagonal(Q,-Q.sum(axis=0))
  err=float(np.max(abs(self.M[width]@g/b-1)));mag=np.max(abs(Q));db=Q*pi[None,:];st=dict(T=float(T),kind=kind,branch=branch,budget=err,long_fraction=float(g[edge[:,1]-edge[:,0]>1].sum()/g.sum()),balance=rel(db,db.T),equilibrium=float(np.max(abs(Q@pi))/(mag*pi.max())),active_long_edges=int(np.sum((edge[:,1]-edge[:,0]>1)&(g>0))))
  if branch!='nnls':assert err<1e-8
  assert st['balance']<1e-11 and st['equilibrium']<1e-11
  self.stats.append(st);self.cache[key]=(Q,st);return Q,st
def affine(s,off,a,w,I,ms):
 w=w/w.sum();x1=1-s.xHII;pi0,_=fs._original_escape_factors(s.Dtau);gamma=pi0*s.Tvv[0];pi,tr=fs.accurate_escape_factors(s.Dtau[None,:]/a[:,None]);inv=np.divide(pi,gamma[None,:],out=np.broadcast_to(1/(a[:,None]*s.Tvv[0]),pi.shape).copy(),where=gamma[None,:]>0);vv=1/(w@inv)
 Lya=fs.LYA_FACT_CM3*s.H_s_inv/(s.nH_cgs*x1);ly=np.einsum('i,i,kij->kj',w,a,I[:,:,311:]);br=ms[:,None]*s.sr[None,:]+3*Lya*x1*ly[:,::-1]*np.array([1.664786871919931,1.])
 bv=vv[None,:]*x1*np.einsum('i,ij,kij->kj',w,1-pi,I[:,:,:311]);cols=np.column_stack((bv.T,s.Tvr.T));Z=cols/vv[:,None]
 M=off[100:180,100:180]+np.diag(vv[100:180]);ab=np.zeros((5,80));ab[2]=np.diag(M)
 for k in [1,2]:ab[2-k,k:]=np.diag(M,k);ab[2+k,:-k]=np.diag(M,-k)
 assert np.max(abs(M[np.abs(np.arange(80)[:,None]-np.arange(80)[None,:])>2]))==0
 Z[100:180]=solve_banded((2,2),ab,cols[100:180],check_finite=False);r=np.linalg.solve(s.Trr-s.Trv@Z[:,3:],br.T-s.Trv@Z[:,:3]);v=Z[:,:3]-Z[:,3:]@r
 rr=s.Trr@r+s.Trv@v-br.T;vr=s.Tvr.T@r+vv[:,None]*v+off@v-bv.T;res=max(np.max(abs(rr)),np.max(abs(vr)))/max(np.max(abs(br)),np.max(abs(bv)),np.max(abs(vv[:,None]*v)),1e-300)
 eq=np.divide(-(s.Tvr.T@r+off@v),x1*gamma[:,None],out=np.zeros_like(v),where=gamma[:,None]>0);out=I[:,:,:311]+(eq.T[:,None,:]-I[:,:,:311])*tr[None,:,:];out[:,:,s.Dtau<=1e-30]=I[:,:,:311][:,:,s.Dtau<=1e-30]
 lyo=np.stack([r[1]/(3*x1),r[0]/x1*np.exp(-fs.E32_EV/s.Tr_eV),r[0]/x1*np.exp(-fs.E42_EV/s.Tr_eV)],axis=1);o=np.concatenate([out,np.broadcast_to(lyo[:,None,:],(3,len(a),3))],axis=2)
 source=np.sum(s.nH_cgs*(s.saha_ratio*x1*s.DAlpha_cgs+s.Alpha_cgs*(s.xe*s.xHII-s.saha_ratio*x1)))
 gas=(s.Beta_s_inv@r-ms*source)/s.H_s_inv
 return float(gas[0]),o,float(res)
def main(kind,N):
 c=context(128);ref=P/'r118c4h_goal_adjoint/goal_q3_128_-0.5.npz';z=np.load(ref);fullhe=z['he'];he=fullhe[:N+1];v=z['rows'][:N+1,1:3].copy();v[:,1]/=3000
 c.v=np.stack([np.interp(fullhe,c.he,c.v[:,j]) for j in range(c.v.shape[1])],axis=1);c.he=fullhe;nr=c.nr;phys=np.load(P/'r118c4z_spectral_split/JOINED.npz');assert np.array_equal(phys['u'],fullhe)
 cold=kind=='reservoir';label='minus' if kind=='physical_minus' else 'base';sh=CubicSpline(fullhe,phys[label+'_S'],axis=0);hh=CubicSpline(fullhe,np.log(phys[label+'_h']));c1=copy(c);c1.clock=SimpleNamespace(S=lambda u:-.5*c.clock.S(u) if u<he[0] else sh(u))
 # Early donor normal ray registry carried to the join, then relative ray evolution.
 Fjoin=phys['base_y'][0,27:36].reshape(3,3)
 pjoin=c.n@np.linalg.inv(Fjoin);djoin=np.linalg.norm(pjoin,axis=1)
 c1.n=pjoin/djoin[:,None];c1.w=c.w/djoin**3;c1.w=c1.w/c1.w.sum()
 np.savez_compressed(D/'RAY_JOIN.npz',n0=c.n,w0=c.w,Fjoin=Fjoin,n=c1.n,w=c1.w)
 m=Map(c1,1.)
 g=Graph(c);gl,gw=leggauss(5);A=np.zeros((N,nr,314,7));ratio=.12;thermal_rows=[];vig=Moments();energy_rows=[];ysb=[];rows=[]
 Cb=5*(1+c.model.f_he+v[0,0]);Tb=.03*c.model.tcmb0_K*np.exp(-he[0])/3000
 # Effective transfer coefficient per proper time: lambda= nH c sigma_eff / H. Fixed sigma_eff set by initial controlled exchange rate.
 sig_eff=0.
 Tr=lambda u:c.model.tcmb0_K*np.exp(-u)/3000
 H=lambda u:np.exp(hh(u))*2.1842852410855023e-18
 y=v[0].copy()
 if cold:
  y[1]=ratio*Tr(he[0]);nh=c.model.cosmology(np.expm1(-he[0]))[1];b0=p.COMPTON_GAMMA_PER_T4_S_INV_K4*(Tr(he[0])*3000)**4/H(he[0])*y[0]/(1+c.model.f_he+y[0]);sig_eff=6.5*b0*H(he[0])/(299792458.*nh)
 ysb=[Tb]
 ys=[y.copy()];lims=[];mi=1e99;resmax=0.;root=0.;t0=time.monotonic()
 for i,r in enumerate(he[1:],1):
  l=he[i-1];h=r-l;mid=(l+r)/2;U=m.mom3(i,l,r,A)
  for t,wt in zip(gl,gw):
   f=(t+1)/2;u=l+h*f;R0=m.t(u)-(u-c.lr);b=p._planck_difference(c.ef[None,:]/(p.KB_NATIVE_EV_K*c.model.tcmb0_K*np.exp(-u)),R0)
   for k in range(5):U[k]+=wt/2*b*f**k
  W=np.einsum('kjm,mrc->kjrc',L,U);ang=[m.state(u) for u in [l,mid,r]]
  def owner(u,yy,j):
   nonlocal resmax
   T=yy[1]*3000;Q,_=g.graph(T,'nnls' if kind=='cold_nnls' else 'wide');off,s=populate(replace(c.model,H=H(u)),z=np.expm1(-u),xHII=yy[0],xe=yy[0],Tm_K=T,incoming_virtual=c.zero[:311],incoming_lyman=c.zero[311:],Q=Q)
   f,o,rr=affine(s,off,*ang[j],W[:,j],mass[:,j]);resmax=max(resmax,rr);return f,o
  y0=y;f0,o0=owner(l,y0,0)
  def trial(dx,ret=False):
   xm=y0[0]+dx/2;T0=y0[1];sc=p.COMPTON_GAMMA_PER_T4_S_INV_K4*(Tr(mid)*3000)**4/H(mid);b=sc*xm/(1+xm+c.model.f_he)
   Cg=1+c.model.f_he+xm;nh=c.model.cosmology(np.expm1(-mid))[1];lam=nh*299792458.*sig_eff/H(mid)
   zt,it=vig.step(T0,b,h,Tr(l),Tr(r),Tb if cold else None,Cg,Cb,lam);T=zt[0]
   yn=np.array([y0[0]+dx,T]);f1,o1=owner(mid,(y0+yn)/2,1);f2,o2=owner(r,yn,2);res=dx-h*(f0+f1+f2);return (res,yn,o0+o1+o2) if ret else res
  width=max(1e-4,4*abs(v[i,0]-v[i-1,0]));dx=brentq(trial,max(-width,-.99*y0[0]),min(width,.99*(1-y0[0])),xtol=1e-19,rtol=1e-14);rr,y,O=trial(dx,True);root=max(root,abs(rr));xm=(y0[0]+y[0])/2;Cg=1+c.model.f_he+xm;bb=p.COMPTON_GAMMA_PER_T4_S_INV_K4*(Tr(mid)*3000)**4/H(mid)*xm/Cg;nh=c.model.cosmology(np.expm1(-mid))[1];lam=nh*299792458.*sig_eff/H(mid)
  zt,it=vig.step(y0[1],bb,h,Tr(l),Tr(r),Tb if cold else None,Cg,Cb,lam);assert abs(zt[0]-y[1])<1e-14
  IT=it[0];comp=bb*((Tr(l)+Tr(r))*h/2-IT);sink=lam*(IT-it[1]) if cold else 0.;ad=2*IT;terr=y[1]-y0[1]-comp+sink+ad;Tm=(y[1]+y0[1])/2
  oldTb=Tb;Tb=zt[1] if cold else Tb;ysb.append(Tb)
  thermal_rows.append([float(y[1]/Tr(r)),float(sink),float(terr)])
  factor=1.5*kB*3000/ev;w0=factor*(1+c.model.f_he+y0[0])*y0[1];w1=factor*(1+c.model.f_he+y[0])*y[1];wm=factor*(1+c.model.f_he+xm);chem=factor*Tm*(y[0]-y0[0]);bath0=factor*Cb*oldTb if cold else 0.;bath1=factor*Cb*Tb if cold else 0.;bathad=2*factor*Cb*it[1] if cold else 0.;batherr=bath1-bath0-wm*sink+bathad
  energy_rows.append([w0,w1,wm*comp,wm*sink,wm*ad,chem,(w1-w0)-(wm*(comp-sink-ad)+chem),bath0,bath1,bathad,batherr,(w1+bath1-w0-bath0)-(wm*(comp-ad)+chem-bathad)]);fr=1/np.expm1(c.tab.energy_eV/(p.KB_NATIVE_EV_K*c.model.tcmb0_K*np.exp(-r)))
  co,ls,mm=reconstruct(O,fr);A[i-1]=co;mi=min(mi,mm);lims.extend([i,*q] for q in ls);ys.append(y.copy())
  rows.append(dict(step=i,u=float(r),root=float(rr),min_positive=float(mm),x=float(y[0]),T=float(y[1]),Tb=float(Tb),H=float(H(r))))
  if i%128==0 or i==N:
   print(kind,i,y.tolist(),mi,flush=True);np.savez_compressed(D/(kind+'_PREFIX.npz'),u=he[:i+1],y=np.array(ys),last=A[i-1],limits=np.array(lims),Tb=np.array(ysb))
  with (D/(kind+'_STEPS.jsonl')).open('a') as f:f.write(json.dumps(rows[-1],allow_nan=False)+'\n')
 rows=np.array(ys);o=dict(kind=kind,steps=N,seconds=time.monotonic()-t0,root=root,matrix_residual=resmax,min_positive=mi,limits=len(lims),final=rows[-1].tolist(),graphs=g.stats,source_sha=sha(ref),thermal=np.array(thermal_rows).tolist(),energy_budget=np.array(energy_rows).tolist(),damped_calls=vig.calls,damped_refused=vig.refused,damped_width=vig.width,sigma_eff_m2=sig_eff,Cb=Cb,physical_sha=sha(P/'r118c4z_spectral_split/JOINED.npz'),scope='joined physical-clock retarded HyRec; early donor ray registry carried to join; conditional prescribed reduced geometry; not full autonomous spectral E-B')
 assert root<1e-14 and resmax<1e-10 and mi>0
 
 np.savez_compressed(D/(kind+'.npz'),u=he,y=rows,last=A[-1],limits=np.array(lims),Tb=np.array(ysb));(D/(kind+'.json')).write_text(json.dumps(o,indent=2,allow_nan=False)+'\n');print(json.dumps({k:v for k,v in o.items() if k!='graphs'}),flush=True)
if __name__=='__main__':main(sys.argv[1],int(sys.argv[2]))
