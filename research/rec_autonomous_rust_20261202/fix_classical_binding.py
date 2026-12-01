"""Separate the reference FLRW HMLA source from the native Bianchi receiver.
The latter's density remains the calibration of its actual scattering graph."""
from pathlib import Path
import hashlib,json,sys,numpy as np
Q=Path(__file__).resolve().parent;W=Q.parents[1];R=Path.home()/'Downloads/htt_r109_original_rec'
sys.path[:0]=[str(R/'research/rec_independent_20261201'),str(R/'src')]
import classical
s=classical.source()
f=W/'rust/rec_microphysics/data/rec_autonomous/atom.bin'
a=np.fromfile(f,dtype='<f8');i=8000+100+311+4*311+6
assert len(a)==11072 or len(a)==11072-0 or len(a)==11072+0 or (a[i]==0.18998716926412007 and a[i+1]==2.7255)
assert a[i]==0.18998716926412007
b=np.r_[a[:i],s.cosmology(0)[1],s.f_he,a[i:]].astype('<f8');b.tofile(f)
j=json.loads((Q/'INPUTS.json').read_text())
for e in j['generated']:
 if e['file']=='atom.bin':e.update(sha256=hashlib.sha256(f.read_bytes()).hexdigest(),bytes=f.stat().st_size)
j['classical_reference_binding']=dict(nh0=s.cosmology(0)[1],fhe=s.f_he,native_nh0=float(a[i]),native_fhe=float(a[i+5]),old_atom_sha=hashlib.sha256(a.tobytes()).hexdigest(),reason='two physically distinct sources; initialization and independent EMLA reference use classical FLRW densities, native graph/atom use native densities')
(Q/'INPUTS.json').write_text(json.dumps(j,indent=2)+'\n');print(j['classical_reference_binding'])
