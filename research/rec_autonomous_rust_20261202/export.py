"""Offline source intake from pinned original REC and prior actual geometry. Rust runtime does not call Python."""
import sys,json,hashlib,math
from pathlib import Path
import numpy as np
from scipy.constants import c
from scipy.interpolate import CubicSpline
W=Path(__file__).resolve().parents[2];Q=Path(__file__).parent
R=Path.home()/'Downloads/htt_r109_original_rec'
D=W/'rust/rec_microphysics/data/rec_autonomous'
sys.path[:0]=[str(W/'research/r118c4bd_two_lane_20261202'),str(R/'research/rec_causal_preparation_20261201'),str(R/'src')]
from clock_probe import bind,m
import classical
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
out=[]
def emit(name,arrays):
 p=D/name
 with p.open('wb') as f:
  for a in arrays:f.write(np.asarray(a,dtype='<f8').tobytes())
 out.append(dict(file=name,sha256=sha(p),bytes=p.stat().st_size));print(name,p.stat().st_size,flush=True)
p=m.HotProblem(None,True);u0=float(p.he[0]);old=p.he.copy();geo=bind(p,.055,1834,16)
tab=p.ctx.model.table
t=p.ctx.tab
source=classical.source()
emit('atom.bin',[tab.log_alpha,tab.log_R2p2s,t.energy_eV,t.integrated_rates_s_inv,[source.hydrogen_post_saha_initial(1600.),source.initial_Tm_steady_K(1600.,source.hydrogen_post_saha_initial(1600.)),source.h,source.omega_cb,source.omega_r_h2,source.omega_de_h2,source.cosmology(0)[1],source.f_he], [p.nh0,p.Tr0,p.scale,p.nu0,p.coef,p.ctx.model.f_he,p.FS],p.freq,p.nu,p.ctx.ef,p.ctx.lr,p.ctx.src,p.ctx.n,p.ctx.w,old[:17]])
for mesh in [8,16]:
 paths=list(map(Path,p.graph_paths))
 paths=sorted(paths,key=lambda a:float(np.load(a)['temperature']))
 xs=np.load(paths[0])[f'x{mesh}'];arr=[[len(paths),len(xs)],xs]
 for f in paths:
  z=np.load(f);assert np.array_equal(xs,z[f'x{mesh}'])
  den=float(z['z0'])*8*np.pi*float(z['nu0'])**2*float(z['dnu'])/c**3*float(z['neutral'])
  C=-z[f'S{mesh}']/den;np.fill_diagonal(C,0);assert np.array_equal(C,C.T) and C.min()>=0
  arr.extend([[float(z['temperature']),float(z['nu0']),float(z['dnu'])],C])
 emit(f'graph{mesh}.bin',arr)
# use actual original splines (forward and inverse) from the source map; grid has same length for each ray.
# Keep exact coefficients and knots, not a fitted substitute.
n=len(p.m.f[0].x)
arr=[[n,p.nr],p.m.f[0].x]
for f,g in zip(p.m.f,p.m.g):
 assert np.array_equal(f.x,p.m.f[0].x)
 arr.extend([f.c.T,g.x,g.c.T])
# p.m.state uses exact D and source shear; export sufficiently resolved cubic for a,w.
ug=np.r_[np.linspace(u0-.055,u0,2049)[:-1],np.linspace(u0,old[16],129)]
s=[p.m.state(float(u)) for u in ug]
aa=np.stack([v[0] for v in s]);ww=np.stack([v[1] for v in s])
hh=np.array([p.H(float(u)) for u in ug]);arr.extend([[len(ug)],ug,CubicSpline(ug,aa,axis=0).c.transpose(1,0,2),CubicSpline(ug,ww,axis=0).c.transpose(1,0,2),CubicSpline(ug,np.log(hh)).c.T])
emit('geometry.bin',arr)
# compact native 16 step comparison: prior long preparation .034, all past donor cells needed for receiving.
raw=Path.home()/'research_cycle_backups/brr_c4bd_20261202/rec/native_raw/native_0.034.npz'
locator=json.loads((W/'research/r118c4bd_two_lane_20261202/native_0.034/RAW_LOCATOR.json').read_text());assert sha(raw)==locator['sha256']
z=np.load(raw);n=1134;A=z['history'];he=z['clock'];p=m.HotProblem(None,True);bind(p,.034,n,16)
assert np.array_equal(p.he,he)
# Exact frozen actual inputs from past accepted history, and reference outgoing moments.
arr=[[16,len(p.x),p.nr],he[n:]]
for j in range(16):
 i=n+j+1;l,r=he[i-1:i+1];xp,xn=z['x'][i-1:i+1];tp,tn=z['T_K'][i-1:i+1]/3000
 J=np.einsum('kjm,mrc->kjrc',p.m0.L,p.moments(i,A))
 zz=p.live_block(i,xp,xn,tp,tn,J,z['dy'][i-1],A,'capture')
 assert np.linalg.norm(zz['y']-z['dy'][i])/np.linalg.norm(z['dy'][i])<1e-9
 blue,_=p.live_blue(i,A,1500*(tp+tn))
 aa,ww=zip(*(p.m.state(float(u)) for u in [l,(l+r)/2,r]))
 arr.extend([[xp,xn,tp*3000,tn*3000,p.H(l),p.H((l+r)/2),p.H(r),blue,zz['res'],zz['thermal']['Rtheta'],zz['thermal']['owned'],zz['thermal']['recoil']],np.array(aa),np.array(ww),J,z['dy'][i-1],z['dy'][i],zz['O']])
 print('native ref',j+1,flush=True)
emit('native16.bin',arr)
# input source hashes; provenance scripts, raw archive, exact original table
sources={str(f):sha(f) for f in paths+[raw,Path(tab.archive_path),R/'research/r118c4bc_hot_capture/hot.py',R/'research/r118c4al_geometric_owner/center.py',R/'research/r118c4y_physical_owner/absolute_updated.py',R/'src/full_bianchi_hyrec/trajectory/primitive_rates.py',R/'src/full_bianchi_hyrec/trajectory/hyrec_two_photon_raman.py']}
(Q/'INPUTS.json').write_text(json.dumps(dict(source=sources,generated=out,geometry=geo,reference='actual 16 native accepted stages at .034 prep; J and blue frozen only for parity test'),indent=2)+'\n')
