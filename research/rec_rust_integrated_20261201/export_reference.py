"""Offline reference conversion only; Rust runtime needs no Python, BASS, REI, or home paths."""
from pathlib import Path
import sys,json,hashlib,math,inspect,textwrap
import numpy as np
from scipy.constants import h,k,e,c
R=Path(__file__).resolve().parents[2];Q=Path(__file__).resolve().parent;D=R/'rust/rec_microphysics/data/rec_integrated'
OLD=R/'research/rec_causal_preparation_20261201'
sys.path.insert(0,str(OLD))
import causal_preparation as m
import extend
import finite_provider as f
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
sources=[]
def emit(name,arrays,src):
 p=D/name
 with p.open('wb') as g:
  for a in arrays:g.write(np.asarray(a,dtype='<f8').tobytes())
 sources.append(dict(file=name,sha256=sha(p),bytes=p.stat().st_size,source=src))
def graph():
 p=m.HotProblem(None,True)
 refs=list(p.graph_paths)
 refs += [Q/'graph_3125/EVENT.npz',Q/'graph_3200/EVENT.npz']
 refs=sorted(set(map(Path,refs)),key=lambda z:float(np.load(z)['temperature']))
 for n in (8,16):
  arrays=[np.array([len(refs),len(np.load(refs[0])[f'x{n}'])])]
  x=np.load(refs[0])[f'x{n}']
  arrays.append(x)
  for path in refs:
   z=np.load(path);assert np.array_equal(z[f'x{n}'],x)
   den=float(z['z0'])*8*np.pi*float(z['nu0'])**2*float(z['dnu'])/c**3*float(z['neutral'])
   C=-z[f'S{n}']/den;np.fill_diagonal(C,0)
   assert np.array_equal(C,C.T) and np.all(C>=0)
   arrays.extend([np.array([float(z['temperature']),float(z['nu0']),float(z['dnu'])]),C])
  emit(f'graphs{n}.bin',arrays,[dict(path=str(a),sha256=sha(a),T=float(np.load(a)['temperature'])) for a in refs])
 # Actual 32 rays, 313 delays, source channel indices; original delay map geometry not embedded.
 emit('delays.bin',[np.array([p.nr,len(p.ctx.lr)]),p.ctx.n,p.ctx.w,p.ctx.lr,p.ctx.src],
      dict(paths=[str(OLD/'causal_preparation.py'),str(R/'research/r118c3t_second_tangent/regular.py')],graph='original context'))
 print('graphs and exact delay labels exported',flush=True)
def replay():
 label='capacity_32_s0.0006_p1';p,src,A,n,x,t,y,geo,pre_sha=extend.prepare(label,16,1)
 path=OLD/'extend_capacity_32_16_r1/RESULT.npz';j=json.loads(path.with_suffix('.json').read_text());raw=np.load(path);assert sha(path)==j['raw_sha'];N=j['accepted'];assert N==13
 A[n:n+N]=raw['history']
 s=textwrap.dedent(inspect.getsource(m.HotProblem.live_block))
 key='return dict(y=y,O=O/FS,';assert s.count(key)==1
 s=s.replace(key,'return dict(debug=dict(C=C,pi=pi,rate=rate,P0=P0,V=V,F0=F0,F1=F1,ar=ar,bl=bl,scale=scale,ix=ix,dt=dt,M=M,rhs=rhs),y=y,O=O/FS,')
 ns=dict(m.HotProblem.live_block.__globals__);exec(compile(s,'extract_frozen_operator','exec'),ns);fn=ns['live_block']
 arrays=[np.array([N,len(p.x)])];rows=[]
 for j0 in range(N):
  i=n+j0+1;l,r=p.he[i-1:i+1];dt=r-l
  xp,xn=raw['x'][j0:j0+2];tp,tn=raw['T_K'][j0:j0+2]/3000
  J=np.einsum('kjm,mrc->kjrc',p.m0.L,p.moments(i,A));z=fn(p,i,xp,xn,tp,tn,J,raw['dy'][j0],A,'capture');d=z['debug']
  assert np.linalg.norm(z['y']-raw['dy'][j0+1])/np.linalg.norm(z['y'])<1e-10
  th=z['thermal'];tr=p.Tr0*np.exp(-np.array([l,r,(l+r)/2]))
  # Native M and rhs are not serialized; Rust assembles them from physical factors.
  arrays.extend([np.array([dt,d['ix'],d['scale'],d['bl'],xp,xn,3000*tp,3000*tn,*tr,p.H((l+r)/2),th['recoil'],th['owned'],p.ctx.model.f_he,th['energy']]),d['C'],d['pi'],d['rate'],d['P0'],d['V'],d['F0'],d['F1'],d['ar'],raw['dy'][j0],z['y']])
  rows.append(dict(step=i,xp=xp,xn=xn,Tp=3000*tp,Tn=3000*tn,ref_gas_residual=z['res'],ref_thermal=th))
 emit('native_replay.bin',arrays,dict(path=str(path),sha256=sha(path),pre_sha=pre_sha,scope='13 actual canonical accepted steps, gas and history fixed; no fitted coefficients'))
 (Q/'NATIVE_REPLAY_REFERENCE.json').write_text(json.dumps(rows,indent=2)+'\n');print('13 reference blocks exported',flush=True)
if __name__=='__main__':
 graph();replay()
 (Q/'BINARY_BINDING.json').write_text(json.dumps(sources,indent=2)+'\n')
