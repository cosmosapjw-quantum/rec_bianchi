"""Audit higher finite shells and independent arbitrary precision Coulomb dipole samples."""
from pathlib import Path
import json,time,math
import numpy as np
import mpmath as mp
import atomic_return as a
D=Path(__file__).resolve().parent

def high(n,l,L,E):
 mp.mp.dps=70;p=mp.sqrt(2*mp.mpf(str(E))/mp.mpf(str(a.Eh)));eta=-1/p;aa=L+1-1j*eta;cc=2*L+2;s=mp.mpf(1)/n+1j*p;w=2j*p/s
 C=2**L*mp.exp(-mp.pi*eta/2)*abs(mp.gamma(L+1+1j*eta))/mp.factorial(2*L+1)
 norm=(mp.mpf(2)/n)**mp.mpf('1.5')*mp.sqrt(mp.factorial(n-l-1)/(2*n*mp.factorial(n+l)))
 z=mp.mpc(0)
 for j in range(n-l):
  b=l+L+4+j;coef=(-1)**j*mp.binomial(n+l,n-l-1-j)*(mp.mpf(2)/n)**j/mp.factorial(j)
  z+=coef*mp.factorial(b-1)*s**(-b)*mp.hyp2f1(aa,b,cc,w)
 q=mp.sqrt(2/(mp.pi*p))*C*p**(L+1)*norm*(mp.mpf(2)/n)**l*z
 assert abs(mp.im(q))<mp.mpf('1e-45')*max(abs(mp.re(q)),mp.mpf('1e-60'))
 return float(mp.re(q))

def main():
 j=json.loads((D/'ATOMIC_RETURN.json').read_text());T=j['Tm'];Tr=j['Tr'];rows=[];checks=[]
 for N in [10,12,14,16,20]:
  t=time.monotonic();r=a.rates(N,T,Tr,128);r['elapsed_s']=time.monotonic()-t;r['alpha_relative_to_canonical']=(np.array(r['alpha'])/j['canonical_alpha_m3_s']).tolist();r['return_eV_per_H_first_interval']=r['return_coefficient_eV_m3_s']*j['nh']*j['x']**2/j['H']*j['dt'];rows.append(r)
 for n,l,L in [(2,0,1),(8,0,1),(12,1,0),(20,0,1),(20,1,2),(20,10,9),(20,19,18)]:
  for E in [.005,.26,1.0]:
   x=float(a.radial_cont(n,l,L,np.array([E]))[0]);y=high(n,l,L,E);err=abs(x-y)/max(abs(y),1e-280);checks.append(dict(n=n,l=l,L=L,E=E,double=x,mp70=y,relative=err));print('RADIAL',n,l,L,E,err,flush=True)
 for N in [8,20]:
  x=a.rates(N,T,Tr,64);y=a.rates(N,T,Tr,128);z=a.rates(N,T,Tr,192)
  print('QUAD',N,[(q['nq'],float(np.max(abs(np.array(q['alpha'])/z['alpha']-1))),float(np.max(abs(np.array(q['K'])/z['K']-1))),abs(q['return_coefficient_eV_m3_s']/z['return_coefficient_eV_m3_s']-1)) for q in [x,y]],flush=True)
  rows.append(dict(N=N,quadrature=[dict(nq=q['nq'],alpha_relative=float(np.max(abs(np.array(q['alpha'])/z['alpha']-1))),K_relative=float(np.max(abs(np.array(q['K'])/z['K']-1))),return_relative=abs(q['return_coefficient_eV_m3_s']/z['return_coefficient_eV_m3_s']-1)) for q in [x,y]]))
 out=dict(scope='finite shell convergence and selected direct arbitrary precision radial integrals, not proof of all-shell or uniform numerical convergence',rows=rows,high_precision=checks,max_sample_relative=max(v['relative'] for v in checks));(D/'ATOMIC_EXTENSION_AUDIT.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n');print('DONE',out['max_sample_relative'],flush=True)
if __name__=='__main__':main()
