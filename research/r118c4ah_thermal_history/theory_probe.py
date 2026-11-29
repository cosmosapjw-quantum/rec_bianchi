from pathlib import Path
import sys,importlib.util,json,hashlib,numpy as np,mpmath as mp
D=Path(__file__).resolve().parent;Y=D.parent/'r118c4y_physical_owner';P=D.parent/'r118c4ag_retarded_interface'
sys.path.insert(0,str(D));import thermal
spec=importlib.util.spec_from_file_location('old',P/'coupled_live.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
from thermal import Moments
ctx=m.m0.context(128);z=np.load(Y/'physical_updated.npz');g=np.load(Y/'PHYSICAL2.npz');u=z['u'];y=z['y'];vig=Moments();mp.mp.dps=60;rows=[]
KT=1.5*1.380649e-23*3000/1.602176634e-19
for i in [1,887,1773]:
 h=float(u[i]-u[i-1]);mid=float((u[i]+u[i-1])/2);xm=float((y[i,0]+y[i-1,0])/2);C=1+ctx.model.f_he+xm;H=float(np.sqrt(g['base_h'][i]*g['base_h'][i-1]))*2.1842852410855023e-18
 tr0=ctx.model.tcmb0_K*np.exp(-u[i-1])/3000;tr1=ctx.model.tcmb0_K*np.exp(-u[i])/3000;B=m.m0.p.COMPTON_GAMMA_PER_T4_S_INV_K4*(np.sqrt(tr0*tr1)*3000)**4/H*xm/C;k=2+B
 end,integ=vig.step(float(y[i-1,1]),B,h,tr0,tr1);v=vig.get(k,h,0);w=vig.get(k,h,1)
 for E in [0.,1e-8,-1e-8]:
  dx=float(y[i,0]-y[i-1,0]);theta0=float(y[i-1,1]);a=-(E/KT+theta0*dx/2)/(C*h);b=-dx/(2*C*h)
  theta=(float(end[0])+a*v)/(1-b*v);s=a+b*theta;I=float(integ[0])+s*w
  mm=lambda z:mp.mpf(float(z));hh=mm(h);kk=mm(k);tt=mm(theta0);bb=mm(B);aa=mm(tr0);sl=(mm(tr1)-aa)/hh;ss=mm(s)
  exact=mp.exp(-kk*hh)*tt+mp.quad(lambda t:mp.exp(-kk*(hh-t))*(bb*(aa+sl*t)+ss),[0,hh])
  U0=KT*(1+ctx.model.f_he+y[i-1,0])*theta0;U1=KT*(1+ctx.model.f_he+y[i,0])*theta
  EC=KT*C*B*(h*(tr0+tr1)/2-I);EA=2*KT*C*I;ledger=(U1-U0)-EC+EA+E
  err=abs(theta-float(exact))/max(abs(float(exact)),1e-300)
  assert err<5e-15 and abs(ledger)<5e-15
  rows.append(dict(step=i,E_gamma_eV_H=E,theta=theta,reference=float(exact),relative_error=err,energy_residual_eV_H=float(ledger),v=v,w=w,particle_compensation=True))
res=dict(rows=rows,source_sha=hashlib.sha256((Y/'physical_updated.npz').read_bytes()).hexdigest(),script_sha=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),vig_calls=vig.calls,vig_refused=vig.refused,vig_relative_width=vig.width,mp_dps=60,assertion_tested='actual donor cells with signed constant exchange and particle heat-capacity compensation; exact Green-function reference')
(D/'THEORY_PROBE.json').write_text(json.dumps(res,indent=2)+'\n');print(json.dumps(res,indent=2))
