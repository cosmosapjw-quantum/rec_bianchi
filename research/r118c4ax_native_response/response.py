"""Actual fixed-gas native affine_block Jacobian and geometric delay dictionary.
The zero incoming base is a differentiation device, not a reconstructed history.
"""
from pathlib import Path
import numpy as np,sys,json,hashlib,time,math,importlib.util
from scipy.constants import h,k,c,e
from scipy.sparse import csc_matrix
from scipy.sparse.linalg import splu
from scipy.interpolate import CubicSpline
from numpy.polynomial.legendre import leggauss
from dataclasses import replace
from copy import copy
from types import SimpleNamespace
from response_math import block_response,project
D=Path(__file__).resolve().parent;R=D.parent;P=R/'r118c4al_geometric_owner';Y=R/'r118c4y_physical_owner';V=R/'r118c4av_weighted_bath'
B=Path.home()/'worktrees/bass-r109-native-20261124/research'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def put(p,z):p.write_text(json.dumps(z,indent=2,allow_nan=False)+'\n')
def rel(a,b):return float(np.linalg.norm(a-b)/max(np.linalg.norm(a),np.linalg.norm(b),1e-300))
def main():
 start=time.monotonic()
 src=P/'center.py';spec=importlib.util.spec_from_file_location('original_center',src);z0=importlib.util.module_from_spec(spec);spec.loader.exec_module(z0)
 m0=z0.m0;FS=z0.FS;I=z0.I;ii=z0.ii;oo=z0.oo
 history=P/'center_match_geo_event_joint_16_1773_fixed_s1.npz';hist=np.load(history);base=np.load(Y/'physical_updated.npz');geo=np.load(Y/'PHYSICAL2.npz')
 cap=np.load(V/'CAPTURE.npz');capmeta=json.loads((V/'CAPTURE.json').read_text());assert capmeta['capture_sha']==sha(V/'CAPTURE.npz') and all(capmeta['byte_parity'].values())
 assert np.array_equal(hist['u'],base['u']) and np.array_equal(geo['u'],base['u']) and np.array_equal(cap['clock'][:,0],hist['u'][1409:1537])
 assert np.array_equal(cap['clock'][:,1],hist['gas_x'][1409:1537]) and np.array_equal(cap['clock'][:,2],hist['gas_T'][1409:1537])
 he=hist['u'];ctx=m0.context(128);ctx.v=np.stack([np.interp(he,ctx.he,ctx.v[:,j]) for j in range(ctx.v.shape[1])],axis=1);ctx.he=he
 sh=CubicSpline(he,geo['base_S'],axis=0);hh=CubicSpline(he,np.log(geo['base_h']));cc=copy(ctx);cc.clock=SimpleNamespace(S=lambda u:-.5*ctx.clock.S(u) if u<he[0] else sh(u))
 m=m0.Map(cc,1.);G=m0.Graph(ctx);H=lambda u:np.exp(hh(u))*2.1842852410855023e-18
 nu=np.asarray(cap['nu']);assert np.all(np.diff(nu)>0)
 bind=json.loads((B/'r118c4aa_calibrated_source/SOURCE_BINDING.json').read_text());states=sorted(bind['states'][1:],key=lambda r:r['T']);ev=np.load(B/'r118c4ak_angular_goal/joint'/states[0]['name']/'EVENT.npz');nu0=float(ev['nu0']);coef=float(ev['dnu'])/np.sqrt(states[0]['T']);E_native=np.insert(ctx.tab.energy_eV[100:180],40,m0.nd.E21_EV);assert E_native.shape==(81,)
 g=np.load(R/'r118c4ao_event_nodes/GRAPH_fine.npz');m_in=int(g['inner_count']);xg=g['x'];d0=float(g['energy_offset_eV'])*e/h
 raw={};rows=[];delays=[]
 ext=np.setdiff1d(np.arange(311),I);assert len(ext)==303
 rng=np.random.default_rng(1729);directions=[(rng.normal(size=9),rng.normal(size=len(ext))) for j in range(3)]
 for step in [1409,1472,1536]:
  j=step-1409;u,x,T,Hc,nh,Tr=map(float,cap['clock'][j]);assert abs(H(u)/Hc-1)<1e-12
  a,w=m.state(u);w=w/w.sum();assert np.max(abs(w-cap['weights'][j]))<1e-12
  Q,_=G.graph(T,'wide');q,inside=z0.geo_mask(Q,E_native,nu0,coef*np.sqrt(T),hist['x'][0],hist['x'][-1])
  off,ss=m0.populate(replace(ctx.model,H=Hc),z=np.expm1(-u),xHII=x,xe=x,Tm_K=T,incoming_virtual=ctx.zero[:311],incoming_lyman=ctx.zero[311:],Q=q)
  ms=m0.mass[:,1];mm=float(ms[0]);J=np.zeros((3,len(a),314))
  F0,F1,end,Z0,Z1,A,rhs=z0.affine_block(ss,off,a,w,J,ms)
  assert Z1.shape==(313,9) and A.shape==(313,313) and len(oo)==304
  Aoo=A[np.ix_(oo,oo)];scale=np.max(abs(Aoo),axis=1);assert np.all(scale>0)
  Aoi=A[np.ix_(oo,ii)]
  residual_f=rel(Aoo@Z1[oo],-Aoi@Z1[ii]);assert residual_f<1e-10
  # Native incident perturbation: J[:,ray,j] = mass[:,stage]*FS*unit for all rays.
  x1=1-x;pi0,_=m0.fs._original_escape_factors(ss.Dtau);gamma=pi0*ss.Tvv[0]
  pi,tr=m0.fs.accurate_escape_factors(ss.Dtau[None,:]/a[:,None])
  inv=np.divide(pi,gamma[None,:],out=np.broadcast_to(1/(a[:,None]*ss.Tvv[0]),pi.shape).copy(),where=gamma[None,:]>0)
  vv=1/(w@inv)
  Bfull=np.zeros((313,len(ext)));Bfull[ext+2,np.arange(len(ext))]=vv[ext]*x1*(w@(1-pi[:,ext]))*FS
  lu=splu(csc_matrix(Aoo/scale[:,None]));ZJ=np.zeros((313,len(ext)));ZJ[oo]=lu.solve(Bfull[oo]/scale[:,None]);resJ=rel(Aoo@ZJ[oo],Bfull[oo]);assert resJ<1e-10
  # Population derivatives per unit dimensionless input, per unit temporal mass.
  def out_deriv(Z,inc,interior):
   r,v=Z[:2],Z[2:];eq=np.divide(-(ss.Tvr.T@r+off@v),x1*gamma[:,None],out=np.zeros_like(v),where=gamma[:,None]>0)
   trbar=w@tr
   out=inc+(eq-inc)*trbar[:,None];out[ss.Dtau<=1e-30]=inc[ss.Dtau<=1e-30];out[I]=interior
   ly=np.stack([r[1]/(3*x1),r[0]/x1*np.exp(-m0.fs.E32_EV/ss.Tr_eV),r[0]/x1*np.exp(-m0.fs.E42_EV/ss.Tr_eV)])
   return np.vstack([out,ly])/FS
  directf=np.zeros((311,9));insidef=np.eye(9)[:8]*FS
  directJ=np.zeros((311,len(ext)));directJ[ext,np.arange(len(ext))]=FS
  Of=out_deriv(Z1,directf,insidef);OJ=out_deriv(ZJ,directJ,np.zeros((8,len(ext))))
  def source_deriv(Z,B):
   r,v=Z[:2],Z[2:];f=-(ss.Tvr.T@r+off@v+gamma[:,None]*v)[I]
   row=np.asarray(B[1].astype(np.longdouble)-A[1].astype(np.longdouble)@Z.astype(np.longdouble),float)
   return np.vstack([f,row])*mm/ss.H_s_inv
  Sf=source_deriv(Z1,np.zeros((313,9)));SJ=source_deriv(ZJ,Bfull);assert rel(Sf,F1)<1e-11
  Gf=(ss.Beta_s_inv@Z1[:2])*mm/ss.H_s_inv;GJ=(ss.Beta_s_inv@ZJ[:2])*mm/ss.H_s_inv
  # Same original affine_block, three independent directional ± probes.
  fbase=hist['source'][step-1,9:]/FS;assert fbase.shape==(9,)
  checks=[]
  for d1,d2 in directions:
   fdelta=d1*max(1.,np.linalg.norm(fbase)/3);jdelta=d2*max(1.,np.linalg.norm(fbase)/3)
   A1=J.copy();A2=J.copy();A1[:,:,ext]=ms[:,None,None]*FS*jdelta[None,None,:];A2[:,:,ext]=-A1[:,:,ext]
   ep=z0.affine_block(ss,off,a,w,A1,ms)[2](fbase+fdelta);em=z0.affine_block(ss,off,a,w,A2,ms)[2](fbase-fdelta)
   oo0=(w@(ep[0][0]-em[0][0]))/(2*FS*mm);sf0=(ep[3]-em[3])/2;gf0=(ep[1]-em[1])/2
   po=Of@fdelta+OJ@jdelta;ps=Sf@fdelta+SJ@jdelta;pg=float(Gf@fdelta+GJ@jdelta)
   errs=[rel(oo0,po),rel(sf0,ps),abs(gf0-pg)/max(abs(gf0),abs(pg),1e-300)]
   assert errs[0]<1e-8 and errs[1]<1e-7 and errs[2]<1e-7,(step,errs)
   checks.append(errs)
  # Physical photon/H conversion for outgoing perturbation on actual AV chart, no population=stock substitution.
  knot=V/f'KNOT_{j+1}.npz';km=json.loads(knot.with_suffix('.json').read_text());assert km['raw_sha']==sha(knot);qg=np.load(knot)['nu']
  Pout=project(nu,qg[m_in:]);phase=8*np.pi*d0/c**3*qg[m_in:]**2*g['wx'][m_in:]/nh
  Nf=phase[:,None]*(Pout@Of[:311])*FS;NJ=phase[:,None]*(Pout@OJ[:311])*FS
  # weighted output is dimensionless f; stock sensitivities photons/H per unit input. Report signs, no positivity inference for arbitrary perturbations.
  row=dict(step=step,u=u,xHII=x,T_K=T,H_s_inv=Hc,ray_weight_parity=float(np.max(abs(w-cap['weights'][j]))),Aoo_shape=list(Aoo.shape),input_cols=len(ext),F_residual=residual_f,J_residual=resJ,directional_max=np.max(np.asarray(checks),axis=0).tolist(),outgoing_interior_norm=float(np.linalg.norm(Of)),outgoing_exterior_norm=float(np.linalg.norm(OJ)),outer_stock_interior_norm=float(np.linalg.norm(Nf)),outer_stock_incoming_norm=float(np.linalg.norm(NJ)),outer_stock_interior_column_sum=Nf.sum(0).tolist(),outer_stock_incoming_signed_fraction=float(np.mean(NJ<0)),outer_occupation_input_diag_min=float(np.min(OJ[ext,np.arange(len(ext))])),outer_occupation_input_diag_max=float(np.max(OJ[ext,np.arange(len(ext))])),F1_rank=int(np.linalg.matrix_rank(F1)),Aoo_row_scaled_condition=float(np.linalg.cond(Aoo/scale[:,None])),knot_sha=sha(knot))
  rows.append(row)
  tag=f's{step}';raw.update({tag+'_Of':Of,tag+'_OJ':OJ,tag+'_Sf':Sf,tag+'_SJ':SJ,tag+'_Gf':Gf,tag+'_GJ':GJ,tag+'_Zf':Z1,tag+'_ZJ':ZJ,tag+'_Nf':Nf,tag+'_NJ':NJ,tag+'_phase':phase,tag+'_external_cols':ext,tag+'_fbase':fbase,tag+'_Aoo':Aoo,tag+'_rhsJ':Bfull[oo]})
  # Actual native retarded blue-face chart (same procedure as C4AL blue).
  face=nu0+21.25*coef*np.sqrt(T);jj=int(np.searchsorted(nu,face));assert jj<len(nu)
  gl,gw=leggauss(16)
  for jj0 in range(jj,min(jj+4,len(nu))):
   gap=math.log(nu[jj0]/face);assert gap>0
   temit=np.array([r(f(u)-gap) for f,r in zip(m.f,m.g)]);assert np.isfinite(temit).all() and np.all(temit<u)
   res=np.array([f(u)-f(t)-gap for f,t in zip(m.f,temit)])
   ts=(u+temit[:,None])/2+(u-temit[:,None])*gl/2
   # All times used here remain within the archived H spline domain.
   assert temit.min()>=he[0]
   dt=(u-temit)/2*((1/H(ts))@gw)
   assert (dt>0).all() and np.max(abs(res))<1e-10
   lag=step-np.searchsorted(he,temit,side='right')+1
   delays.append(dict(step=step,native_index=jj0,nu_Hz=float(nu[jj0]),face_Hz=face,delay_lna_min=float((u-temit).min()),delay_lna_max=float((u-temit).max()),delay_s_min=float(dt.min()),delay_s_max=float(dt.max()),lag_steps_min=int(lag.min()),lag_steps_max=int(lag.max()),inverse_residual=float(np.max(abs(res)))))
   raw[f'{tag}_delay_{jj0}']=np.stack([temit,dt,res])
  print('NATIVE_RESPONSE',step,row['directional_max'],row['outer_stock_interior_norm'],row['outer_stock_incoming_norm'],delays[-4:],flush=True)
 np.savez_compressed(D/'RESPONSE.npz',**raw)
 put(D/'RESPONSE.json',dict(scope='Actual fixed-gas fixed-geometry native affine block derivatives, normalized temporal mass; incoming perturbations not a captured incident trajectory; outgoing physical stock projection on fixed AV chart only; independent exact retarded geometry delays. Not full dynamical return or gas-root derivative.',rows=rows,delays=delays,raw_sha=sha(D/'RESPONSE.npz'),sources={str(f.relative_to(R)):sha(f) for f in [src,history,Y/'physical_updated.npz',Y/'PHYSICAL2.npz',Y/'absolute_updated.py',V/'CAPTURE.npz',R/'r118c4ao_event_nodes/GRAPH_fine.npz']},seconds=time.monotonic()-start))
if __name__=='__main__':main()
