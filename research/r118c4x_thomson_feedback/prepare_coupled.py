"""Generate one actual retarded feedback iteration with finite H, shear, and limiter."""
from pathlib import Path
D=Path(__file__).resolve().parent;W=D.parent/'r118c4w_constraint_h'
s=(W/'finite_history.py').read_text()
s=s.replace('from finite_h import *','from pathlib import Path\nimport sys\nsys.path.insert(0,str(Path(__file__).resolve().parent.parent/"r118c4w_constraint_h"))\nfrom finite_h import *\nfrom copy import copy\nfrom types import SimpleNamespace\nfrom scipy.interpolate import CubicSpline')
# base module globals from finite_h point to the old research path. Override D but not P.
s=s.replace('def main(N=256,mode="constraint"):', 'D=Path(__file__).resolve().parent\ndef main(N=1773,mode="finite_constraint"):')
s=s.replace('M0=Map(c,-.5);M1=Map(c,-.5-ep);','''M0=Map(c,-.5);geo=np.load(D.parent/'FEEDBACK.npz');assert np.array_equal(geo['u'],he)
 deltaS=CubicSpline(he,geo['vig_2_response'][:,0].reshape(-1,3,3),axis=0)
 def ds(u):
  if u<he[0]:return -ep*c.clock.S(u)
  return deltaS(u)
 c1=copy(c);c1.clock=SimpleNamespace(S=lambda u:-.5*c.clock.S(u)+ds(u));M1=Map(c1,1.);''')
# replace hub formula with actual shear increment from feedback spline, keep original gas and H source baseline.
a="h0=np.interp(u,c.ge,c.g['h']);S=c.clock.S(u);sigma2=float(np.sum(S*S));D0=1-.5**2*sigma2/6;D1=1-(-.5-ep)**2*sigma2/6\n  geo=(((-.5-ep)**2-.5**2)*sigma2/6)/D1"
b="h0=np.interp(u,c.ge,c.g['h']);S=-.5*c.clock.S(u);dS=ds(u);dS2=float(np.sum(dS*(2*S+dS)));D0=1-np.sum(S*S)/6;D1=D0-dS2/6\n  geo=dS2/(6*D1)"
assert s.count(a)==1;s=s.replace(a,b)
s=s.replace("scope='finite paired H,x,T,geometry and incident source coefficients; relative Hamiltonian closure with prescribed shear/coframe and rest of matter; actual finite positivity reconstruction, not autonomous Einstein evolution'","scope='one feedback iteration: actual relative Thomson shear/radiation response from prior finite gas history sets new retarded map; current gas and H solved through relative Hamiltonian closure; baseline defect-corrected prescribed shear and rest matter. Finite limiter reconstruction. Not converged autonomous Einstein-Boltzmann.'")
s=s.replace('baseline_sha=sha(ref),scope=',"baseline_sha=sha(ref),feedback_sha=sha(D.parent/'FEEDBACK.npz'),scope=")
# keep prior comparison, root logs; output path nested
s=s.replace("D=D/sys.argv[2];D.mkdir(exist_ok=False);main(int(sys.argv[1]),sys.argv[2])","D=D/'coupled';D.mkdir(exist_ok=False);main(int(sys.argv[1]) if len(sys.argv)>1 else 1773,'finite_constraint')")
(D/'coupled_history.py').write_text(s)
