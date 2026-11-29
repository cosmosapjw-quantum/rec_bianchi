from pathlib import Path
D=Path(__file__).resolve().parent
s=(D/'coupled.py').read_text()
a=s.index('   if liveT:\n    def residual(v):')
b=s.index('   else:\n    z=brentq',a)
s=s[:a]+'''   if liveT:
    upper=min(Tr0*np.exp(-r)/3000,2*Tr0*np.exp(-mid)/3000-tt,max(Ts)/3000)*(1-1e-12)
    lower=max(min(Ts)/3000,.1*Tr0*np.exp(-r)/3000,tt-2/3000)
    assert lower<upper
    def xr(t):
     z=brentq(lambda x:trial(x,t)[0],lo,hi,xtol=5e-15,rtol=1e-14);res,d=trial(z,t);return float(d[-3][0]),z,res,d
    a0=xr(lower);b0=xr(upper)
    Cg=1+ctx.model.f_he+(xx+b0[1])/2;Bc=m0.p.COMPTON_GAMMA_PER_T4_S_INV_K4*(Tr0*np.exp(-mid))**4/H(mid)*(xx+b0[1])/2/Cg;vm=vig.get(2+Bc,dt,0)
    bracket=dict(step=i,substeps=substeps,initial_T_K=tt*3000,lower_T_K=lower*3000,upper_T_K=upper*3000,lower_Rtheta=a0[0],upper_Rtheta=b0[0],upper_x=b0[1],upper_Ekin=float(b0[3][-1].sum()),upper_extra_kinetic_required_eV_H=b0[0]*KT*Cg*dt/vm)
    with (D/f'GUARD_S{substeps}.jsonl').open('a') as f:f.write(json.dumps(bracket)+'\\n')
    if a0[0]*b0[0]>0:status='NO_SIGN_CHANGE_ON_TESTED_BRACKET';print(status,bracket,flush=True);break
    tsol=brentq(lambda t:xr(t)[0],lower,upper,xtol=5e-15,rtol=1e-14);tr,z,res,data=xr(tsol)
    if max(abs(res),abs(tr))>5e-12:raise ValueError(('JOINT_ROOT',i,res,tr))
'''+s[b:]
s=s.replace("name=f'{mode}_{n}_{original_N}_{thermal}_s{substeps}'","name=f'guard_{mode}_{n}_{original_N}_{thermal}_s{substeps}'")
(D/'capture_guard.py').write_text(s)
