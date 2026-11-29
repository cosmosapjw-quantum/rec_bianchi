"""Independent augmented exponential check on every actual accepted thermal interval."""
from pathlib import Path
import sys,json,hashlib,numpy as np
from scipy.linalg import expm
from scipy.interpolate import CubicSpline
D=Path(__file__).resolve().parent
from absolute import context,p,Moments
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 c=context(128);rows=[]
 for name,kind,geo in [('physical_corrected','base','PHYSICAL'),('physical_minus','minus','PHYSICAL'),('physical_updated','base','PHYSICAL2'),('reservoir','base','PHYSICAL')]:
  f=D/(name+'.npz');z=np.load(f);j=json.loads((D/(name+'.json')).read_text());u,y,Tb=z['u'],z['y'],z['Tb'];cold=name=='reservoir';phys=np.load(D/(geo+'.npz'));hh=CubicSpline(phys['u'],np.log(phys[kind+'_h']));cb=j['Cb'];err=0.;ei=0.;entropy_min=1e300;vig=Moments()
  for i,(l,r) in enumerate(zip(u[:-1],u[1:])):
   h=r-l;t=(r+l)/2;H=np.exp(hh(t))*2.1842852410855023e-18;Tr=lambda u:c.model.tcmb0_K*np.exp(-u)/3000
   x=(y[i,0]+y[i+1,0])/2;cg=1+c.model.f_he+x;B=p.COMPTON_GAMMA_PER_T4_S_INV_K4*(Tr(t)*3000)**4/H*x/cg;nh=c.model.cosmology(np.expm1(-t))[1];lam=nh*299792458.*j['sigma_eff_m2']/H
   if cold:
    A=np.array([[-(2+B+lam),lam],[lam*cg/cb,-(2+lam*cg/cb)]]);q=np.array([y[i,1],Tb[i]]);g0=np.array([B*Tr(l),0.]);g1=np.array([B*Tr(r),0.]);target=np.array([y[i+1,1],Tb[i+1]]);entropy_min=min(entropy_min,lam*cg*(q[0]-q[1])**2/(q[0]*q[1]))
   else:A=np.array([[-(2+B)]]);q=y[i,1:];g0=np.array([B*Tr(l)]);g1=np.array([B*Tr(r)]);target=y[i+1,1:]
   n=len(q);M=np.zeros((4*n,4*n));M[:n,:n]=A;M[:n,n:2*n]=np.eye(n);M[n:2*n,2*n:3*n]=np.eye(n);M[3*n:,:n]=np.eye(n)
   sol=expm(h*M)@np.r_[q,g0,(g1-g0)/h,np.zeros(n)];v,it=vig.step(q[0],B,h,Tr(l),Tr(r),Tb[i] if cold else None,cg,cb,lam)
   err=max(err,float(np.max(abs(sol[:n]-target))),float(np.max(abs(sol[:n]-v))));ei=max(ei,float(np.max(abs(sol[3*n:]-it))))
  e=np.asarray(j['energy_budget']);row=dict(case=name,steps=len(u)-1,expm_endpoint_abs=err,expm_integral_abs=ei,gas_energy_residual_eV=float(np.max(abs(e[:,6]))),reservoir_energy_residual_eV=float(np.max(abs(e[:,10]))),total_energy_residual_eV=float(np.max(abs(e[:,11]))),entropy_production_min=entropy_min if cold else None,graph_variance=max(g['budget'] for g in j['graphs']),graph_balance=max(g['balance'] for g in j['graphs']),graph_branches={k:sum(g['branch']==k for g in j['graphs']) for k in sorted(set(g['branch'] for g in j['graphs']))},history_sha=sha(f))
  assert err<1e-12 and ei<1e-12 and row['total_energy_residual_eV']<1e-12 and row['graph_variance']<1e-8;rows.append(row);print(json.dumps(row),flush=True)
 (D/'THERMAL_CHECK.json').write_text(json.dumps(dict(rows=rows,scope='VigilODE I00,I01,I02 versus independent augmented matrix exponential at actual frozen intervals; total gas+bath thermal energy exchange; no claim microscopic bath model'),indent=2,allow_nan=False)+'\n')
if __name__=='__main__':main()
