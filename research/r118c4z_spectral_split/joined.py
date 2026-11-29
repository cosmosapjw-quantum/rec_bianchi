"""Actual BASS collisionless particle stock plus reduced Thomson and gas-energy owner.
No fitted anisotropic residual. Type I normal frame, finite reference temperature rates.
Gas path is actual prior history until the next retarded recomputation.
"""
from pathlib import Path
import numpy as np,sys,ast,json,hashlib,time
from scipy.integrate import solve_ivp
from scipy.interpolate import CubicSpline
from types import SimpleNamespace
D=Path(__file__).resolve().parent;P=D.parent;X=P/'r118c4x_thomson_feedback';B=Path.home()/'worktrees/bass-r109-native-20261124/research';sys.path.insert(0,str(P/'r118c4w_constraint_h'))
from finite_h import context
from numpy.polynomial.legendre import leggauss
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def norm(x):return float(np.linalg.norm(x))
def rel(a,b):return norm(a-b)/max(norm(b),1e-300)
I=np.eye(3);H0=2.1842852410855023e-18;C0=299792458.;SIG=6.6524587051e-29;EV=1.602176634e-19;KB=1.380649e-23;RHO0=3*C0*C0*H0*H0/(8*np.pi*6.67430e-11);OG=5.4437488671046486e-5;OL=.684908
def stf(x):
 x=(x+x.T)/2;return x-I*np.trace(x)/3
def extract(path,names,ns):
 tree=ast.parse(path.read_text());t=ast.Module(body=[ast.ImportFrom(module='__future__',names=[ast.alias(name='annotations')],level=0)]+[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names],type_ignores=[]);ast.fix_missing_locations(t);exec(compile(t,str(path),'exec'),ns);assert all(n in ns for n in names)
def main():
 c=context(128);z=np.load(X/'FEEDBACK.npz');u=z['u'];old=np.load(P/'r118c4t_paired_wide/FULL_FD_0.npz');gas0=np.load(P/'r118c4y_physical_owner/physical_updated.npz')['y']*np.array([1.,3000.]);gasp=CubicSpline(u,gas0,axis=0);g0=u[0];g1=u[-1];q0=-.5*c.clock.S(g0)
 # Source exact particle construction, with actual canonical registry reinitialized at accepted start.
 T=B/'r118c4t_owner_spin';n0=np.load(T/'OWNER.npz');n=n0['n'];w=n0['w']
 E=np.array([[[1/np.sqrt(2),0,0],[0,-1/np.sqrt(2),0],[0,0,0]],[[-1/np.sqrt(6),0,0],[0,-1/np.sqrt(6),0],[0,0,2/np.sqrt(6)]],[[0,1/np.sqrt(2),0],[1/np.sqrt(2),0,0],[0,0,0]],[[0,0,1/np.sqrt(2)],[0,0,0],[1/np.sqrt(2),0,0]],[[0,0,0],[0,0,1/np.sqrt(2)],[0,1/np.sqrt(2),0]]])
 ns={'np':np,'E':E,'leggauss':leggauss};extract(T/'study.py',['particles'],ns);q,wt,mm,cold=ns['particles'](n,w)
 Y=D.parent/'r118c4y_physical_owner';ns={'np':np,'pstf_rank2':stf};extract(Y/'htt_rhs.py',['raychaudhuri_rhs','shear_rhs'],ns);extract(Y/'htt_constraints.py',['gauss_constraint_residual'],ns);extract(Y/'htt_dynamics.py',['_stf','shear_rhs_from_physical','shear_rhs_from_normalized'],ns)
 def particle(a,F):
  v=q@np.linalg.inv(F);e=np.hypot(np.linalg.norm(v,axis=1),a*mm);rho=(cold*a+wt@e)/a**4;P0=(v.T*(wt/e))@v/a**4
  return rho,P0
 def quantities(t,y,gas):
  a=np.exp(t);S=y[:9].reshape(3,3);J=y[9:18].reshape(3,3);P0=y[18:27].reshape(3,3);F=y[27:36].reshape(3,3);rg=y[36];hr=y[37];x,T=gas(t);dx,dT=gas(t,1)
  nh=c.model.cosmology(np.expm1(-t))[1];f=1+c.model.f_he+x;W=1.5*KB*f*T;U=W+13.598286071938324*EV*x;Up=1.5*KB*(dx*T+f*dT)+13.598286071938324*EV*dx;g=nh*U/RHO0;pg=2*nh*W/(3*RHO0);transfer=nh*(Up+2*W)/RHO0
  rhoN,PN=particle(a,F);rhoG=rg/a**4;Ptot=PN+rhoG*(I/3+P0)+pg*I;rho=rhoN+rhoG+g;D0=1-np.sum(S*S)/6;h=np.sqrt((rho+OL)/D0);Pi=stf(Ptot);sig=h*S
  Hdot=ns['raychaudhuri_rhs'](H=h,sigma_ab=sig,matter=SimpleNamespace(rho=rho,p=np.trace(Ptot)/3),lambda_value=3*OL,kappa=3)
  sd=ns['shear_rhs'](H=h,sigma_ab=sig,S_ab=np.zeros((3,3)),pi_ab=Pi,kappa=3)
  sd2=ns['shear_rhs_from_physical'](h,sig,Pi,3);assert norm(sd-sd2)<1e-12*max(norm(sd),1.)
  qd=-1-Hdot/h**2;Sp=sd/h**2-S*Hdot/h**2
  # Physical source photon energy, not a blackbody-temperature redefinition.
  gam=C0*SIG*nh*x/(H0*h);Jp=4*S/15-.3*gam*J;Pp=-8*S/15-gam*(P0+J/5)
  rgp=-rg*np.sum(S*P0)-a**4*transfer
  Fp=S@F;hp=-hr*(1+qd)
  # Independent local continuity of represented collisionless stock and all terms.
  v=q@np.linalg.inv(F);dv=-v@S;en=np.hypot(np.linalg.norm(v,axis=1),a*mm);den=(np.sum(v*dv,axis=1)+(a*mm)**2)/en
  rnprime=(cold*a+wt@den)/a**4-4*rhoN;rgprime=rgp/a**4-4*rhoG;gprime=nh*(Up-3*U)/RHO0
  cons=(rnprime+rgprime+gprime+3*rho+np.trace(Ptot)+np.sum(S*Pi))/max(abs(rho),1.)
  gauss=ns['gauss_constraint_residual'](hr,rho,3*OL,hr*S,0.,kappa=3)/(3*h*h)
  gauss_alg=ns['gauss_constraint_residual'](h,rho,3*OL,sig,0.,kappa=3)/(3*h*h)
  return np.r_[Sp.ravel(),Jp.ravel(),Pp.ravel(),Fp.ravel(),rgp,hp],dict(h=h,q=qd,gas=g,rhoN=rhoN,rhoG=rhoG,PN=PN,Pi=Pi,gauss=gauss,gauss_alg=gauss_alg,conservation=cons,gamma=gam,transfer=transfer)
 def initial(S,J,P0,gas):
  pre=np.load(D/'PREHISTORY.npz')['Radau'][-1];fac=np.linalg.norm(S)/np.linalg.norm(q0);F=I+fac*(pre[:9].reshape(3,3)-I);F/=np.linalg.det(F)**(1/3);rg=OG*np.exp(fac**2*pre[45]);y=np.r_[S.ravel(),fac*pre[27:45],F.ravel(),rg,1.]
  y[-1]=quantities(g0,y,gas)[1]['h'];return y
 rows=[];arr={'u':u,'gas0':gas0};start=time.monotonic()
 # independent positive/negative scaled shear branches under same physical stock.
 j0=z['vig_2_base'][0,0].reshape(3,3);p0=z['vig_2_base'][0,1].reshape(3,3)
 for label,fac,method,tol in [('base',1.,'DOP853',2e-11),('base_ref',1.,'Radau',2e-12)]:
  y=initial(fac*q0,fac*j0,fac*p0,gasp);sol=solve_ivp(lambda t,y:quantities(t,y,gasp)[0],(g0,g1),y,t_eval=u,method=method,rtol=tol,atol=tol*1e-3,max_step=.001)
  assert sol.success and sol.y.shape==(38,len(u));ys=sol.y.T;meta=[quantities(t,v,gasp)[1] for t,v in zip(u,ys)]
  h=np.array([v['h'] for v in meta]);ss=ys[:,:9].reshape(-1,3,3);ff=ys[:,27:36].reshape(-1,3,3)
  row=dict(case=label,method=method,nfev=sol.nfev,max_gauss_diff=max(abs(v['gauss']) for v in meta),max_gauss_algebraic=max(abs(v['gauss_alg']) for v in meta),max_continuity=max(abs(v['conservation']) for v in meta),det_max=float(np.max(abs(np.linalg.det(ff)-1))),h_initial=float(h[0]),h_final=float(h[-1]),S_terminal=norm(ss[-1]),max_P=norm(ys[:,18:27],),min_radiation=float(ys[:,36].min()),max_transfer=max(abs(v['transfer']) for v in meta))
  assert row['max_gauss_diff']<1e-9 and row['max_continuity']<1e-12 and row['det_max']<1e-8 and row['min_radiation']>0.
  arr[label+'_y']=ys;arr[label+'_h']=h;arr[label+'_S']=ss;arr[label+'_Pi']=np.array([v['Pi'] for v in meta]);arr[label+'_PN']=np.array([v['PN'] for v in meta]);arr[label+'_gauss']=np.array([v['gauss'] for v in meta]);arr[label+'_energy_res']=np.array([v['conservation'] for v in meta]);rows.append(row);print(json.dumps(row),flush=True)
 # Actual physical owner compared to prior prescribed geometry; not expected to coincide.
 out=dict(rows=rows,base_vs_ref=rel(arr['base_y'],arr['base_ref_y']),shear_vs_ref=rel(arr['base_S'],arr['base_ref_S']),H_vs_ref=rel(arr['base_h'],arr['base_ref_h']),prior_H_relative=rel(arr['base_h'],np.interp(u,c.ge,c.g['h'])),prior_S_relative=rel(arr['base_S'],z['Sbase']),prehistory_sha=sha(D/'PREHISTORY.npz'),source_sha=sha(Y/'SOURCE_ID.json'),particle_source_sha=sha(T/'study.py'),particle_registry_sha=sha(T/'OWNER.npz'),gas_sha=sha(Y/'physical_updated.npz'),seconds=time.monotonic()-start,scope='Type I normal frame; actual BASS canonical massive particle formula and radiation STF moment closure, BASS cosmology; gas prior prescribed until recomputed, no inferred residual stress; coframe and STF radiation moments inherited from prescribed elastic prehistory; accepted interval uses prescribed prior gas source; join not a fully source-closed atomic prehistory; not full spectral EB')
 np.savez_compressed(D/'JOINED.npz',**arr);(D/'JOINED.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n');print(json.dumps({k:v for k,v in out.items() if k!='rows'},indent=2),flush=True)
if __name__=='__main__':main()
