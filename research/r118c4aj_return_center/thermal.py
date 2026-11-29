"""Finite-capacity energy-exchange reservoir using exact pinned VigilODE damped moments."""
from pathlib import Path
import numpy as np,ctypes as ct,json,hashlib,gzip
D=Path(__file__).resolve().parent
KB=1.380649e-23;EV=1.602176634e-19
class Moments:
 def __init__(self):
  v=json.loads((D/'SOURCE_ID.json').read_text());p=Path(v['abi_path'])
  if not p.exists():
   arc=D.parent/'r118c4x_thomson_feedback/libvig.so.gz';raw=gzip.decompress(arc.read_bytes());assert hashlib.sha256(raw).hexdigest()==v['abi_sha'];p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
  assert hashlib.sha256(p.read_bytes()).hexdigest()==v['abi_sha'];self.l=ct.CDLL(str(p));self.l.probe_env.restype=ct.c_int;assert self.l.probe_env()==0
  ptr=np.ctypeslib.ndpointer(dtype=np.float64,flags='C_CONTIGUOUS');self.l.moment.argtypes=[ct.c_double,ct.c_double,ct.c_size_t,ct.c_size_t,ptr];self.l.moment.restype=ct.c_int;self.calls=0;self.width=0.;self.refused=0
 def get(self,k,h,r):
  x=np.zeros(2);rc=self.l.moment(k,h,0,r,x);self.calls+=1;self.refused+=int(rc!=0);assert rc==0,(k,h,r)
  m=x.mean();self.width=max(self.width,float((x[1]-x[0])/max(abs(m),1e-300)));return m
 def step(self,T,B,h,Tr0,Tr1,bath=None,Cg=None,Cb=None,L=0.):
  if bath is None:
   k=2+B;y0=np.array([T]);C=np.array([1.]);A=np.array([[-k]]);g0=np.array([B*Tr0]);g1=np.array([B*Tr1])
  else:
   C=np.array([Cg,Cb]);A=np.array([[-(2+B+L),L],[L*Cg/Cb,-(2+L*Cg/Cb)]]);y0=np.array([T,bath]);g0=np.array([B*Tr0,0.]);g1=np.array([B*Tr1,0.])
  c=np.sqrt(C);M=c[:,None]*A/c[None,:];assert np.max(abs(M-M.T))<1e-10*max(np.max(abs(M)),1.)
  ev,Q=np.linalg.eigh((M+M.T)/2);assert max(ev)<0
  y=Q.T@(c*y0);a=Q.T@(c*g0);b=Q.T@(c*(g1-g0)/h);k=-ev
  v=np.array([self.get(x,h,0) for x in k]);w=np.array([self.get(x,h,1) for x in k]);z=np.array([self.get(x,h,2) for x in k])
  end=(Q@(np.exp(-k*h)*y+v*a+w*b))/c
  IT=(Q@(v*y+w*a+z*b/2))/c
  return end,IT
