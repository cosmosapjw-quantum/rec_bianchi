"""Independent scalar quadrature of actual archived thermal candidate residual."""
from pathlib import Path
import numpy as np,json,math,hashlib
from scipy.integrate import quad
from scipy.constants import k,e
from coupled import Problem
D=Path(__file__).resolve().parent
def main():
 p=Problem();j=json.loads((D/'COUPLED.json').read_text());rows=[]
 for v in j['thermal']:
  i=v['step'];l,r=p.he[i-1:i+1];mid=(l+r)/2;dt=r-l;xp,xn=p.hist['gas_x'][i-1:i+1];tp,tn=p.hist['gas_T'][i-1:i+1]/3000;Cg=1+p.ctx.model.f_he+(xp+xn)/2;KT=1.5*k*3000/e
  Trl=p.Tr0*np.exp(-l)/3000;Trr=p.Tr0*np.exp(-r)/3000;Trm=p.Tr0*np.exp(-mid);B=p.m0.p.COMPTON_GAMMA_PER_T4_S_INV_K4*Trm**4/p.H(mid)*((xp+xn)/2)/Cg;lam=2+B
  # Different quadrature and direct thermal integration, no hypergeometric evaluation.
  v0,v1,v2=[dt**(m+1)*quad(lambda q:math.exp(-lam*dt*(1-q))*q**m/math.factorial(m),0.,1.,epsabs=1e-13,epsrel=1e-13)[0] for m in range(3)]
  du=KT*((1+p.ctx.model.f_he+xn)*tn-(1+p.ctx.model.f_he+xp)*tp);part=v['capacity_eV_H'];Eg=v['recoil_eV_H']
  assert abs(part-KT*.5*(tp+tn)*(xn-xp))<1e-20
  for a in v['rows']:
   owned=a['owned_energy_eV_H'];force=-(Eg+part-owned)/(KT*Cg*dt);slope=B*(Trr-Trl)/dt
   pred=np.exp(-lam*dt)*tp+v0*(B*Trl+force)+v1*slope;integ=v0*tp+v1*(B*Trl+force)+v2*slope
   comp=KT*Cg*B*(dt*(Trl+Trr)/2-integ);adi=2*KT*Cg*integ
   dr=(tn-pred)*3000-a['temperature_residual_K'];de=du-comp+adi+Eg-owned-a['energy_residual_eV_H']
   assert abs(dr)<1e-10 and abs(de)<1e-13,(i,a['mode'],dr,de)
   rows.append(dict(step=i,mode=a['mode'],temperature_delta_K=float(dr),energy_delta_eV_H=float(de),lambda_dt=float(lam*dt)))
 out=dict(scope='Independent scalar quadrature of actual prescribed-temperature first-law candidate; original ABI unavailable, analytic and quadrature parity, no live root',rows=rows,source_sha=hashlib.sha256((D/'COUPLED.json').read_bytes()).hexdigest())
 (D/'THERMAL_AUDIT.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n');print(out,flush=True)
if __name__=='__main__':main()
