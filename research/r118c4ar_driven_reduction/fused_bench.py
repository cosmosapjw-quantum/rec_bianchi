"""Compiled no-allocation same-clock comparison against the actual Python diagonal reference."""
from pathlib import Path
import os,sys,ctypes as ct,subprocess as sp,hashlib,json,gzip,time,math
import numpy as np
from driven import prep,sha,put,clock
D=Path(__file__).resolve().parent;P=D.parent/'r118c4ao_event_nodes';Q=D.parent/'r118c4ap_adaptive_moments'
F=ct.POINTER(ct.c_double);I=ct.POINTER(ct.c_int)
def p(a):return a.ctypes.data_as(F)
def ip(a):return a.ctypes.data_as(I)
def main():
 tmp=Path.home()/'r118c4ar_rec_fused.so';assert not tmp.exists();args=['g++','-O3','-march=native','-ffp-contract=off','-std=c++17','-shared','-fPIC',str(D/'fused.cpp'),'-o',str(tmp)]
 with (D/'FUSED_BUILD.log').open('w') as f:sp.run(args,stdout=f,stderr=sp.STDOUT,check=True,timeout=60)
 z=gzip.compress(tmp.read_bytes(),compresslevel=4,mtime=0);(D/'FUSED_BINARY.gz').write_bytes(z);assert hashlib.sha256(gzip.decompress(z)).hexdigest()==sha(tmp)
 lib=ct.CDLL(str(tmp));full=lib.full_stepper;red=lib.reduced_stepper
 full.argtypes=[ct.c_int,ct.c_int,ct.c_double,I,F,F,F,F,F,F,F,F];red.argtypes=[ct.c_int,ct.c_int,ct.c_double,I,F,F,F,F,F,F,F,F,F];full.restype=red.restype=ct.c_int
 g=np.load(P/'GRAPH_fine.npz');m=int(g['inner_count']);x=np.ascontiguousarray(g['x'][:m]);scale=float(g['scale']);ep=float(g['energy_offset_eV']);snap=[dict(np.load(D/f'KNOT_{z}.npz')) for z in [1300,1100,900]];meta=json.loads((D/'RESULT.json').read_text());n=snap[0]['N'][:m]/scale;p0=snap[1]['Pi'][:m]/scale
 coeff=[[v['d'],v['b']/scale,v['K'],float(v['H'])/scale] for v in snap];part=json.loads((Q/'PARTITIONS.json').read_text());raw=np.load(D/'DRIVEN.npz');rows=[]
 def arrs(c):return [np.ascontiguousarray([v[k] for v in c],dtype=np.float64) for k in range(4)]
 fc=arrs(coeff)
 for name in ['base39','uniform78','adaptive156','uniform156']:
  gs=[np.array(a) for a in part[name]['groups'] if a[0]<m];H,A,X,G,rc0=prep(x,gs,p0,coeff);rc=arrs(rc0);X=np.ascontiguousarray(X);G=np.ascontiguousarray(G);y=H.T@n
  for lane,ts in [('physical',np.array(meta['clock_seconds'])),('relaxation_ramp',np.array(meta['ramp_seconds']))]:
   dt=ts[-1]/128;t=np.arange(1,129)*dt;i=np.clip(np.searchsorted(ts,t,side='right')-1,0,1).astype(np.int32);f=np.ascontiguousarray((t-ts[i])/(ts[i+1]-ts[i]));assert np.all((f>=-1e-13)&(f<=1+1e-13))
   a=n.copy();b=y.copy();o0=np.zeros(4);o1=np.zeros(4)
   def run_full():a[:]=n;return full(m,128,dt,ip(i),p(f),*[p(v) for v in fc],p(x),p(a),p(o0))
   def run_red():b[:]=y;return red(len(gs),128,dt,ip(i),p(f),*[p(v) for v in rc],p(X),p(G),p(b),p(o1))
   assert run_full()==run_red()==0
   af=raw[f'{name}_{lane}_128_full'];br=raw[f'{name}_{lane}_128_reduced'];lf=raw[f'{name}_{lane}_128_full_ledger'];lr=raw[f'{name}_{lane}_128_reduced_ledger']
   assert np.max(abs(af-a))<1e-12*max(af.max(),1.) and np.max(abs(br-b))<1e-12*max(br.max(),1.)
   # Recoil row suffers large cancellation; compare scaled physical energy, not only total balance.
   assert abs(o0[0]-lf[-1,5])*scale*ep<1e-12*max(abs(lf[-1,5]*scale*ep),1e-8)
   assert abs(o1[0]-lr[-1,5])*scale*ep<1e-12*max(abs(lr[-1,5]*scale*ep),1e-8)
   t0=[[],[]];repeat=100;batch=8
   for j in range(repeat):
    for lane0 in [j%2,1-j%2]:
     fn=[run_full,run_red][lane0];start=time.perf_counter_ns()
     for _ in range(batch):assert fn()==0
     t0[lane0].append((time.perf_counter_ns()-start)/1e9/batch)
   tm=[float(np.median(t)) for t in t0];rows.append(dict(name=name,clock=lane,full_states=m,reduced_states=len(y),full_s=tm[0],reduced_s=tm[1],speedup=tm[0]/tm[1],full_recoil_eV_H=float(o0[0]*scale*ep),reduced_recoil_eV_H=float(o1[0]*scale*ep),full_stock_maxabs=float(np.max(abs(af-a))),reduced_stock_maxabs=float(np.max(abs(br-b))),full_times=t0[0],reduced_times=t0[1]))
   print(name,lane,tm,tm[0]/tm[1],flush=True)
 put(D/'FUSED.json',dict(scope='actual fused C++ 128-step same-clock hot loops, includes interpolation/BE/guard/energy and resets, no allocations, all actual lanes guard-pass; Python fallback not timed, setup excluded, interleaved concurrent host, no autonomous production claim',command=args,compiler=sp.check_output(['g++','--version'],text=True).splitlines()[0],binary_sha=sha(tmp),source_sha=sha(D/'fused.cpp'),data_sha=sha(D/'DRIVEN.npz'),rows=rows))
if __name__=='__main__':main()
