"""Frozen-Cg finite first-law root with exact damped moments."""
import numpy as np,math
from scipy.special import hyp1f1
from scipy.constants import k,e
def thermal_balance(xp,xn,tp,tn,dt,Trl,Trr,Trm,H,Eg,owned,fhe,compton=4.914668e-22):
    assert dt>0 and H>0 and min(tp,tn)>0 and 0<xp<1 and 0<xn<1
    xm=(xp+xn)/2;Cg=1+fhe+xm;KT=1.5*k*3000/e
    B=compton*Trm**4/H*xm/Cg;lam=2+B
    v=[dt**(j+1)*float(hyp1f1(1,j+2,-lam*dt))/math.factorial(j+1) for j in range(3)]
    part=KT*.5*(tp+tn)*(xn-xp);force=-(Eg+part-owned)/(KT*Cg*dt)
    slope=B*(Trr-Trl)/dt
    pred=np.exp(-lam*dt)*tp+v[0]*(B*Trl+force)+v[1]*slope
    integ=v[0]*tp+v[1]*(B*Trl+force)+v[2]*slope
    du=KT*((1+fhe+xn)*tn-(1+fhe+xp)*tp)
    comp=KT*Cg*B*(dt*(Trl+Trr)/2-integ);adi=2*KT*Cg*integ
    re=du-comp+adi+Eg-owned;rt=tn-pred
    return dict(Rtheta=float(rt),energy=float(re),identity_defect=float(re-KT*Cg*rt),capacity=float(part),recoil=float(Eg),owned=float(owned),delta_thermal=float(du),compton=float(comp),adiabatic=float(adi),lambda_dt=float(lam*dt))
