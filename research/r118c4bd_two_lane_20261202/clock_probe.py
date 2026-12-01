"""Extend actual native ray map, keep same labels and original anchor."""
import sys,numpy as np,json
from pathlib import Path
from scipy.interpolate import CubicSpline,PchipInterpolator
from scipy.integrate import solve_ivp
from copy import copy
R=Path.home()/'Downloads/htt_r109_original_rec';D=Path(__file__).parent
sys.path[:0]=[str(R/'research/rec_causal_preparation_20261201'),str(R/'src')]
import causal_preparation as m
def bind(p,span,n,post=16):
 old=p.he.copy();u0=old[0];he=np.r_[np.linspace(u0-span,u0,n+1)[:-1],old[:post+1]]
 oldm=p.m;ctx=p.ctx;cc=copy(oldm.c);cc.he=he
 # Original map's clock function already has the prior/post splice.
 lo=he[0]-max(cc.lr)-.002;hi=he[-1];assert lo>=ctx.ge[0]
 rhs=lambda u,z:(-oldm.lam*cc.clock.S(u)@z.reshape(3,3)).ravel()
 a=solve_ivp(rhs,(u0,lo),np.eye(3).ravel(),method='DOP853',rtol=2e-13,atol=2e-15,dense_output=True)
 b=solve_ivp(rhs,(u0,hi),np.eye(3).ravel(),method='DOP853',rtol=2e-13,atol=2e-15,dense_output=True)
 assert a.success and b.success
 grid=np.linspace(lo,hi,16385);z=np.empty((len(grid),9));v=grid<u0;z[v]=a.sol(grid[v]).T;z[~v]=b.sol(grid[~v]).T
 z=z.reshape(-1,3,3);d=np.linalg.norm(np.einsum('tij,nj->tni',z,cc.n),axis=-1);ell=grid[:,None]-np.log(d);assert np.min(np.diff(ell,axis=0))>0
 mm=type(oldm).__new__(type(oldm));mm.c=cc;mm.lam=oldm.lam;mm.n=oldm.n;mm.nr=oldm.nr;mm.lr=oldm.lr;mm.events=0
 mm.D=CubicSpline(grid,z,axis=0);mm.f=[CubicSpline(grid,ell[:,i],extrapolate=False) for i in range(mm.nr)];mm.g=[CubicSpline(ell[:,i],grid,extrapolate=False) for i in range(mm.nr)]
 mm.inv_err=max(float(np.max(abs(mm.g[i](mm.f[i](grid[::29]))-grid[::29]))) for i in range(mm.nr))
 t=mm.t(u0);coverage=float(np.mean(t>=he[0]));err=float(np.max(abs(t-oldm.t(u0))))
 oldH=p.H;gp=PchipInterpolator(ctx.ge,np.log(ctx.g['h']),extrapolate=False);anchor=float(gp(u0))
 p.H=lambda u:oldH(u) if u>=u0 else float(oldH(u0)*np.exp(gp(u)-anchor))
 p.he=he;p.ctx.he=he;p.m=mm
 # Keep native graph at low T; additional source-qualified high-temperature COM nodes.
 for path in [R/'research/rec_causal_preparation_20261201/graph_3031/EVENT.npz',R/'research/rec_rust_integrated_20261201/graph_3125/EVENT.npz',R/'research/rec_rust_integrated_20261201/graph_3200/EVENT.npz']:
  q=np.load(path);T=float(q['temperature'])
  if T in p.Ts:continue
  from scipy.constants import c
  den=float(q['z0'])*8*np.pi*p.nu0**2*float(q['dnu'])/c**3*float(q['neutral']);k=-q['S16']/den;np.fill_diagonal(k,0)
  assert np.array_equal(q['x16'],p.x) and T>p.Ts[-1] and np.array_equal(k,k.T) and k.min()>=0
  p.Ts=np.r_[p.Ts,T];p.K.append(k);p.Es.append(q['E16']/den);p.graph_paths[str(path)]=m.sha(path)
 # Check every receive endpoint of nominal prep grid (actual ray-channel delays).
 min_delay=float(min(np.min(u-mm.t(u)) for u in he[::max(1,len(he)//20)]))
 # Blue delay uses material T approximately Tr for this domain probe only.
 blue=[]
 for u in he[::max(1,len(he)//20)]:
  T=p.Tr0*np.exp(-u);face=p.nu0+21.25*p.coef*np.sqrt(T);j=np.searchsorted(p.nu,face)
  delay=np.log(p.nu[j]/face);blue.append(min(u-g(f(u)-delay) for f,g in zip(mm.f,mm.g)))
 return dict(span=span,n=n,coverage=coverage,retarded_min=float(t.min()),start=float(he[0]),max_delay=float(u0-t.min()),overlap_t_error=err,det=float(np.max(abs(np.linalg.det(z[::29])-1))),inverse=mm.inv_err,min_sampled_delay=min_delay,min_sampled_blue=float(min(blue)),dt=float(max(np.diff(he))),T_start=float(p.Tr0*np.exp(-he[0])),graph_t=p.Ts.tolist())
if __name__=='__main__':
 rows=[]
 for span in [.034,.044]:
  p=m.HotProblem(None,True);rows.append(bind(p,span,int(np.ceil(span/3e-5))))
 (D/'R7_NUMERIC.json').write_text(json.dumps(rows,indent=2)+'\n');print(rows)
