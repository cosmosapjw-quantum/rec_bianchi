"""Instrument the source-owned nonlinear prefix at step99/100 and first emitting cell."""
from pathlib import Path
D=Path(__file__).resolve().parent;P=D.parent/'r118c4q_full_gas_diffusion'
s=(P/'small_fd.py').read_text()
def ch(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b)
ch("A[i-1]=co;mi0=min(mi0,mi)","A[i-1]=co;mi0=min(mi0,mi)\n  if i in [1,98,99,100]:np.savez_compressed(D/f'LOCAL_{delta:+g}_{i}.npz',co=co,U=U,gas=yn,clock=np.array([l,r]))")
(D/'prefix.py').write_text(s)
