"""Ray-resolved native local block + strictly past endpoint interpolation.
Not a derivative of the original weak temporal moment / active limiter scheme.
"""
from pathlib import Path
import numpy as np,sys,json,hashlib,time,math,importlib.util
from scipy.constants import h,k,c,e
from scipy.sparse import csc_matrix
from scipy.sparse.linalg import splu
from scipy.interpolate import CubicSpline
from dataclasses import replace
from copy import copy
from types import SimpleNamespace
from causal_math import donors,gather,scatter
D=Path(__file__).resolve().parent;R=D.parent;P=R/'r118c4al_geometric_owner';Y=R/'r118c4y_physical_owner';V=R/'r118c4av_weighted_bath';X=R/'r118c4ax_native_response'
B=Path.home()/'worktrees/bass-r109-native-20261124/research'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def put(p,z):p.write_text(json.dumps(z,indent=2,allow_nan=False)+'\n')
def rel(a,b):return float(np.linalg.norm(a-b)/max(np.linalg.norm(a),np.linalg.norm(b),1e-300))
class Local:
 def __init__(self,z0,ss,off,a,w):
  self.z0=z0;self.ss=ss;self.off=off;self.a=a;self.w=w/w.sum();self.I=z0.I;self.oo=z0.oo;self.FS=z0.FS
  w=self.w;m0=z0.m0;x1=1-ss.xHII;ms=np.array([1.,0.,0.]);self.ms=ms
  J=np.zeros((3,len(a),313));F0,F1,end,Z0,Z1,A,rhs=z0.affine_block(ss,off,a,w,J,ms)
  self.Zf=Z1/self.FS;self.Aoo=A[np.ix_(self.oo,self.oo)];self.sc=np.max(abs(self.Aoo),axis=1)
  self.lu=splu(csc_matrix(self.Aoo/self.sc[:,None]))
  self.row_res=rel(self.Aoo@Z1[self.oo],-A[np.ix_(self.oo,z0.ii)]@Z1[z0.ii]);assert self.row_res<1e-10
  pi0,_=m0.fs._original_escape_factors(ss.Dtau);gamma=pi0*ss.Tvv[0]
  pi,tr=m0.fs.accurate_escape_factors(ss.Dtau[None,:]/a[:,None])
  inv=np.divide(pi,gamma[None,:],out=np.broadcast_to(1/(a[:,None]*ss.Tvv[0]),pi.shape).copy(),where=gamma[None,:]>0)
  vv=1/(w@inv);Lya=m0.fs.LYA_FACT_CM3*ss.H_s_inv/(ss.nH_cgs*x1)
  self.br=np.c_[vv[None,:]*x1*w[:,None]*(1-pi),np.zeros(len(w)),3*Lya*x1*w*a*1.664786871919931]
  self.br[:,self.I]=0.;self.ridx=np.r_[np.arange(311)+2,1,0]
  E=np.divide(-np.c_[ss.Tvr.T,off],x1*gamma[:,None],out=np.zeros((311,313)),where=gamma[:,None]>0)
  E[ss.Dtau<=1e-30]=0.;E[self.I]=0.
  tr=tr.copy();tr[:,ss.Dtau<=1e-30]=0.;tr[:,self.I]=0.
  self.tr=tr;self.direct=1-tr;self.direct[:,self.I]=0.
  self.E=np.zeros((314,313));self.E[:311]=E
  self.E[311,1]=1/(3*x1);self.E[312,0]=np.exp(-m0.fs.E32_EV/ss.Tr_eV)/x1;self.E[313,0]=np.exp(-m0.fs.E42_EV/ss.Tr_eV)/x1
  self.Fpop=np.zeros((9,313));self.Fpop[:8]=(-np.c_[ss.Tvr.T,off]-np.c_[np.zeros((311,2)),np.diag(gamma)])[self.I]/ss.H_s_inv
  self.Fpop[8]=-A[1]/ss.H_s_inv
  self.Gpop=np.r_[ss.Beta_s_inv,np.zeros(311)]/ss.H_s_inv
  assert rel(self.Fpop@self.Zf*self.FS,F1)<1e-10
 def apply(self,f,j,return_z=False):
  rhs=np.zeros(313);np.add.at(rhs,self.ridx,np.sum(self.br*j,axis=0))
  z=self.Zf@f;z[self.oo]+=self.lu.solve(rhs[self.oo]/self.sc)
  eq=self.E@z
  o=np.zeros((len(self.w),314));o[:,:311]=self.tr*eq[None,:311]+self.direct*j[:,:311];o[:,311:]=eq[None,311:];o[:,self.I]=f[None,:8]
  if return_z:return o,z
  return o
 def transpose(self,q):
  zbar=self.E.T@np.r_[np.sum(self.tr*q[:,:311],axis=0),np.sum(q[:,311:],axis=0)]
  fbar=self.Zf.T@zbar;fbar[:8]+=q[:,self.I].sum(0)
  v=np.zeros(313);v[self.oo]=self.lu.solve(zbar[self.oo],trans='T')/self.sc
  jbar=self.br*v[self.ridx][None,:];jbar[:,:311]+=self.direct*q[:,:311]
  return fbar,jbar
 def native_check(self,f,j):
  # Original affine_block uses physical temporal moments. +/- signed direction at same fixed gas.
  J=self.ms[:,None,None]*self.FS*j[None,:,:]
  ep=self.z0.affine_block(self.ss,self.off,self.a,self.w,J,self.ms)[2](f)
  em=self.z0.affine_block(self.ss,self.off,self.a,self.w,-J,self.ms)[2](-f)
  o,z=self.apply(f,j,True);out=(ep[0][0]-em[0][0])/(2*self.FS)
  predF=self.Fpop@z*self.FS;predG=float(self.Gpop@z*self.FS)
  F=(ep[3]-em[3])/2;G=(ep[1]-em[1])/2
  return [rel(o,out),rel(predF,F),abs(predG-G)/max(abs(predG),abs(G),1e-300)]
def main():
 start=time.monotonic();rng=np.random.default_rng(1729)
 srcfile=P/'center.py';spec=importlib.util.spec_from_file_location('original_center',srcfile);z0=importlib.util.module_from_spec(spec);spec.loader.exec_module(z0);m0=z0.m0
 history=P/'center_match_geo_event_joint_16_1773_fixed_s1.npz';hist=np.load(history);base=np.load(Y/'physical_updated.npz');geo=np.load(Y/'PHYSICAL2.npz');cap=np.load(V/'CAPTURE.npz')
 prior=json.loads((X/'RESPONSE.json').read_text());assert prior['raw_sha']==sha(X/'RESPONSE.npz')
 for p,h0 in prior['sources'].items():assert sha(R/p)==h0
 assert np.array_equal(hist['u'],base['u']) and np.array_equal(geo['u'],base['u']) and np.array_equal(cap['clock'][:,0],hist['u'][1409:1537])
 he=hist['u'];ctx=m0.context(128);ctx.v=np.stack([np.interp(he,ctx.he,ctx.v[:,j]) for j in range(ctx.v.shape[1])],axis=1);ctx.he=he
 sh=CubicSpline(he,geo['base_S'],axis=0);hh=CubicSpline(he,np.log(geo['base_h']));cc=copy(ctx);cc.clock=SimpleNamespace(S=lambda u:-.5*ctx.clock.S(u) if u<he[0] else sh(u))
 m=m0.Map(cc,1.);G=m0.Graph(ctx);H=lambda u:np.exp(hh(u))*2.1842852410855023e-18
 nu=np.asarray(cap['nu']);native_src=np.asarray(ctx.src,int);assert native_src.shape==(313,) and native_src.min()>=0 and native_src.max()<314
 bind=json.loads((B/'r118c4aa_calibrated_source/SOURCE_BINDING.json').read_text());states=sorted(bind['states'][1:],key=lambda r:r['T']);ev=np.load(B/'r118c4ak_angular_goal/joint'/states[0]['name']/'EVENT.npz');nu0=float(ev['nu0']);coef=float(ev['dnu'])/np.sqrt(states[0]['T']);E_native=np.insert(ctx.tab.energy_eV[100:180],40,m0.nd.E21_EV)
 steps=np.arange(1472,1537);clock=he[steps];K=len(steps);nr=ctx.nr;local=[];tm=[];bf=[];bw=[];bsource=[];checks=[];raw={}
 for idx,step in enumerate(steps):
  j=step-1409;u,x,T,Hc,nh,Tr=map(float,cap['clock'][j]);assert u==clock[idx] and x==hist['gas_x'][step] and T==hist['gas_T'][step] and abs(H(u)/Hc-1)<1e-12
  a,w=m.state(u);w=w/w.sum();assert np.max(abs(w-cap['weights'][j]))<1e-12
  Q,_=G.graph(T,'wide');q,inside=z0.geo_mask(Q,E_native,nu0,coef*np.sqrt(T),hist['x'][0],hist['x'][-1])
  off,ss=m0.populate(replace(ctx.model,H=Hc),z=np.expm1(-u),xHII=x,xe=x,Tm_K=T,incoming_virtual=ctx.zero[:311],incoming_lyman=ctx.zero[311:],Q=q)
  loc=Local(z0,ss,off,a,w);local.append(loc)
  qtime=m.t(u);assert qtime.shape==(nr,313) and (qtime<u).all();tm.append(qtime)
  face=nu0+21.25*coef*np.sqrt(T);jj=int(np.searchsorted(nu,face));gap=math.log(nu[jj]/face);te=np.array([g(f(u)-gap) for f,g in zip(m.f,m.g)])[:,None];assert (te<u).all()
  bf.append(te);bw.append(w);bsource.append(jj)
  if idx in [0,32,64]:
   fdir=rng.normal(size=9);jdir=rng.normal(size=(nr,313));qdir=rng.normal(size=(nr,314))
   err=loc.native_check(fdir,jdir);assert max(err)<1e-7,(step,err)
   fo=loc.apply(fdir,jdir);fa,ja=loc.transpose(qdir);lhs=float(np.sum(fo*qdir));rhs=float(fdir@fa+np.sum(jdir*ja));dot=abs(lhs-rhs)/max(abs(lhs),abs(rhs),1.)
   assert dot<1e-11
   checks.append(dict(step=int(step),native_rel=err,local_dot=dot))
  if idx%16==0:print('LOCAL',step,loc.row_res,flush=True)
 tm=np.array(tm);bf=np.array(bf);bw=np.array(bw);bsource=np.array(bsource)
 # Smooth and impulse normalized occupation directions, not imposed physical new gas histories.
 smooth=np.sin(np.linspace(.1,2.,K))[:,None]*rng.normal(size=(1,9));imp=np.zeros((K,9));imp[0,0]=1.
 raw.update(clock=clock,steps=steps,source_indices=native_src,retarded_clock=tm,blue_clock=bf,blue_weights=bw,blue_indices=bsource,smooth=smooth,impulse=imp)
 for key in ['Aoo','sc','Zf','br','E','tr','direct']:
  raw[key]=np.stack([getattr(v,key) for v in local])
 raw['oo']=local[0].oo;raw['I']=local[0].I;raw['ridx']=local[0].ridx
 results=[];histories={}
 for mode in ['hold','linear']:
  li=mode=='linear';maps=[donors(clock,tm[i],i,li) for i in range(K)];blue=[donors(clock,bf[i],i,li) for i in range(K)]
  jall,wall=map(np.array,zip(*maps));jb,wb=map(np.array,zip(*blue))
  for i in range(1,K):assert np.max(jall[i][wall[i]>0],initial=-1)<i and np.max(jb[i][wb[i]>0],initial=-1)<i
  def forward(f,feedback=True):
   O=np.zeros((K,nr,314))
   for i,l in enumerate(local):
    j=gather(O,*maps[i],native_src) if feedback else np.zeros((nr,313));O[i]=l.apply(f[i],j)
   b=np.array([bw[i]@gather(O,*blue[i],bsource[i:i+1])[:,0] for i in range(K)])
   return O,b
  def transpose(q,blueq):
   bar=q.copy();fb=np.zeros((K,9))
   for i in range(K):
    scatter(bar,*blue[i],bsource[i:i+1],bw[i,:,None]*blueq[i])
   for i in range(K-1,-1,-1):
    fb[i],jbar=local[i].transpose(bar[i]);scatter(bar,*maps[i],native_src,jbar)
   return fb
  q=rng.normal(size=(K,nr,314));bq=rng.normal(size=K);O,b=forward(smooth);fb=transpose(q,bq)
  lhs=float(np.sum(q*O)+bq@b);rhs=float(np.sum(fb*smooth));dot=abs(lhs-rhs)/max(abs(lhs),abs(rhs),1.)
  assert dot<1e-10,(mode,dot,lhs,rhs)
  # Blue-only pullback tested independently on impulse, not same random projection.
  oi,bi=forward(imp);bseed=np.linspace(.1,1.,K);fi=transpose(np.zeros_like(O),bseed)
  bd=abs(float(bseed@bi)-float(np.sum(fi*imp)))/max(abs(float(bseed@bi)),abs(float(np.sum(fi*imp))),1.)
  assert bd<1e-11
  on,bn=forward(smooth,False);oi0,bi0=forward(imp,False)
  assert np.all(np.isfinite(O)) and np.all(np.isfinite(oi))
  r=dict(mode=mode,history_dot=dot,blue_impulse_dot=bd,active_incident_samples=int(np.count_nonzero(wall.sum(-1)>0)),prewindow_samples=int(np.count_nonzero(wall.sum(-1)==0)),two_donor_samples=int(np.count_nonzero(wall[...,1]>0)),smooth_out_norm=float(np.linalg.norm(O)),smooth_feedback_relative=rel(O,on),smooth_blue_norm=float(np.linalg.norm(b)),smooth_blue_feedback_relative=rel(b,bn),impulse_blue_peak=float(np.max(abs(bi))),impulse_blue_peak_step=int(steps[np.argmax(abs(bi))]),impulse_blue_feedback_relative=rel(bi,bi0),first_nonzero_blue_step=int(steps[np.flatnonzero(bi)[0]]) if np.any(bi) else None)
  results.append(r);histories[mode]=(O,b,oi,bi)
  raw.update({mode+'_indices':jall,mode+'_weights':wall,mode+'_blue_indices':jb,mode+'_blue_weights':wb,mode+'_smooth_out':O,mode+'_smooth_blue':b,mode+'_no_feedback_out':on,mode+'_no_feedback_blue':bn,mode+'_impulse_out':oi,mode+'_impulse_blue':bi,mode+'_impulse_blue_no_feedback':bi0,mode+'_q':q,mode+'_bq':bq,mode+'_fbar':fb,mode+'_blue_impulse_fbar':fi})
  print('HISTORY',r,flush=True)
 gap=[rel(a,b) for a,b in zip(histories['hold'],histories['linear'])]
 np.savez_compressed(D/'HISTORY.npz',**raw)
 put(D/'HISTORY.json',dict(scope='fixed actual gas and geometry, endpoint perturbation recurrence with strict earlier donors and native ray-specific local response. Hold/linear alternatives, no original weak history reconstruction or gas-root derivative.',steps=[int(steps[0]),int(steps[-1])],endpoints=K,rays=nr,incident_cols=313,outgoing_cols=314,local_checks=checks,max_block_res=max(l.row_res for l in local),rows=results,hold_linear_relative=gap,source_sha=prior['sources'],previous_response_sha=sha(X/'RESPONSE.npz'),raw_sha=sha(D/'HISTORY.npz'),seconds=time.monotonic()-start))
if __name__=='__main__':main()
