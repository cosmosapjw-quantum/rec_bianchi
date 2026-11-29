"""Temperature-dependent width-2 diffusion in the actual weak retarded owner."""
from pathlib import Path
import sys,json,hashlib,time,importlib.util
import numpy as np
from scipy.optimize import linprog,nnls,brentq
from scipy.linalg import solve_banded
from dataclasses import replace
from feedback import Moments,kB,ev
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
def main(kind):
 c=context(128);ref=P/'r118c4h_goal_adjoint/goal_q3_128_-0.5.npz';z=np.load(ref);fullhe=z['he'];N=128;he=fullhe[:N+1];v=z['rows'][:N+1,1:3].copy();v[:,1]/=3000
 c.v=np.stack([np.interp(fullhe,c.he,c.v[:,j]) for j in range(c.v.shape[1])],axis=1);c.he=fullhe;nr=c.nr;m=Map(c,-.5);g=Graph(c);gl,gw=leggauss(5);A=np.zeros((N,nr,314,7));cold=kind!='warm';ratio=.12;thermal_rows=[];vig=Moments();energy_rows=[]
 Tr=lambda u:c.model.tcmb0_K*np.exp(-u)/3000
 H=lambda u:np.interp(u,c.ge,c.g['h'])*2.1842852410855023e-18
 y=v[0].copy()
 if cold:y[1]=ratio*Tr(he[0])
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
   eta=6.5-5.0*(mid-he[0])/(he[-1]-he[0]) if cold else 0.;bath=eta*b;kappa=2+b+bath;T=T0*np.exp(-kappa*h)+b*Tr(mid)*vig.get(kappa,h,0);yn=np.array([y0[0]+dx,T]);f1,o1=owner(mid,(y0+yn)/2,1);f2,o2=owner(r,yn,2);res=dx-h*(f0+f1+f2);return (res,yn,o0+o1+o2) if ret else res
  width=max(1e-4,4*abs(v[i,0]-v[i-1,0]));dx=brentq(trial,max(-width,-.99*y0[0]),min(width,.99*(1-y0[0])),xtol=1e-19,rtol=1e-14);rr,y,O=trial(dx,True);root=max(root,abs(rr));xm=(y0[0]+y[0])/2;bb=p.COMPTON_GAMMA_PER_T4_S_INV_K4*(Tr(mid)*3000)**4/H(mid)*xm/(1+xm+c.model.f_he);eta=6.5-5.0*(mid-he[0])/(he[-1]-he[0]) if cold else 0.;Tm=(y[1]+y0[1])/2;bath=eta*bb;kappa=2+bb+bath;Teq=bb*Tr(mid)/kappa;IT=Teq*h+(y0[1]-Teq)*vig.get(kappa,h,0);comp=bb*(Tr(mid)*h-IT);sink=bath*IT;ad=2*IT;terr=y[1]-y0[1]-comp+sink+ad
  thermal_rows.append([float(y[1]/Tr(r)),float(sink),float(terr)])
  factor=1.5*kB*3000/ev;w0=factor*(1+c.model.f_he+y0[0])*y0[1];w1=factor*(1+c.model.f_he+y[0])*y[1];wm=factor*(1+c.model.f_he+xm);chem=factor*Tm*(y[0]-y0[0]);energy_rows.append([w0,w1,wm*comp,wm*sink,wm*ad,chem,(w1-w0)-(wm*(comp-sink-ad)+chem)]);fr=1/np.expm1(c.tab.energy_eV/(p.KB_NATIVE_EV_K*c.model.tcmb0_K*np.exp(-r)))
  co,ls,mm=reconstruct(O,fr);A[i-1]=co;mi=min(mi,mm);lims.extend([i,*q] for q in ls);ys.append(y.copy())
  if i%32==0:print(kind,i,y.tolist(),mi,flush=True)
 rows=np.array(ys);o=dict(kind=kind,steps=N,seconds=time.monotonic()-t0,root=root,matrix_residual=resmax,min_positive=mi,limits=len(lims),final=rows[-1].tolist(),graphs=g.stats,source_sha=sha(ref),thermal=np.array(thermal_rows).tolist(),energy_budget=np.array(energy_rows).tolist(),damped_calls=vig.calls,damped_refused=vig.refused,damped_width=vig.width,scope='actual 128-step cold bath with multi-edge affine completion and exact frozen damping moment from VigilODE, thermal energy budget including composition; external bath not autonomous cosmology')
 assert root<1e-14 and resmax<1e-10 and mi>0
 if not cold:
  old=np.load(P/'r118c4r_onset_wide/SMALL_FD_0.npz');o['warm_gas_max_gap']=np.max(abs(rows-old['y']),axis=0).tolist();o['warm_last_relative']=rel(A[-1],old['last'])
 np.savez_compressed(D/(kind+'.npz'),u=he,y=rows,last=A[-1],limits=np.array(lims));(D/(kind+'.json')).write_text(json.dumps(o,indent=2,allow_nan=False)+'\n');print(json.dumps({k:v for k,v in o.items() if k!='graphs'}),flush=True)
if __name__=='__main__':main(sys.argv[1])
