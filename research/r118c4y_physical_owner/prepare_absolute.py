"""Generate physical-clock native HyRec absolute history and controlled finite reservoir."""
from pathlib import Path
D=Path(__file__).resolve().parent;X=D.parent/'r118c4x_thomson_feedback'
s=(X/'cold_multi.py').read_text()
s=s.replace('from feedback import Moments,kB,ev','from thermal import Moments,KB as kB,EV as ev\nfrom copy import copy\nfrom types import SimpleNamespace\nfrom scipy.interpolate import CubicSpline')
s=s.replace('def main(kind):','def main(kind,N):')
s=s.replace('N=128;he=fullhe[:N+1]','he=fullhe[:N+1]')
a="c.v=np.stack([np.interp(fullhe,c.he,c.v[:,j]) for j in range(c.v.shape[1])],axis=1);c.he=fullhe;nr=c.nr;m=Map(c,-.5);g=Graph(c);gl,gw=leggauss(5);A=np.zeros((N,nr,314,7));cold=kind!='warm';ratio=.12;thermal_rows=[];vig=Moments();energy_rows=[]"
b="""c.v=np.stack([np.interp(fullhe,c.he,c.v[:,j]) for j in range(c.v.shape[1])],axis=1);c.he=fullhe;nr=c.nr;phys=np.load(D/'PHYSICAL.npz');assert np.array_equal(phys['u'],fullhe)
 cold=kind=='reservoir';label='minus' if kind=='physical_minus' else 'base';sh=CubicSpline(fullhe,phys[label+'_S'],axis=0);hh=CubicSpline(fullhe,np.log(phys[label+'_h']));c1=copy(c);c1.clock=SimpleNamespace(S=lambda u:-.5*c.clock.S(u) if u<he[0] else sh(u));m=Map(c1,1.)
 g=Graph(c);gl,gw=leggauss(5);A=np.zeros((N,nr,314,7));ratio=.12;thermal_rows=[];vig=Moments();energy_rows=[];ysb=[];rows=[]
 Cb=5*(1+c.model.f_he+v[0,0]);Tb=.03*c.model.tcmb0_K*np.exp(-he[0])/3000
 # Effective transfer coefficient per proper time: lambda= nH c sigma_eff / H. Fixed sigma_eff set by initial controlled exchange rate.
 sig_eff=0."""
assert s.count(a)==1;s=s.replace(a,b)
s=s.replace("H=lambda u:np.interp(u,c.ge,c.g['h'])*2.1842852410855023e-18","H=lambda u:np.exp(hh(u))*2.1842852410855023e-18")
s=s.replace("if cold:y[1]=ratio*Tr(he[0])","if cold:\n  y[1]=ratio*Tr(he[0]);nh=c.model.cosmology(np.expm1(-he[0]))[1];b0=p.COMPTON_GAMMA_PER_T4_S_INV_K4*(Tr(he[0])*3000)**4/H(he[0])*y[0]/(1+c.model.f_he+y[0]);sig_eff=6.5*b0*H(he[0])/(299792458.*nh)\n ysb=[Tb]")
a="eta=6.5-5.0*(mid-he[0])/(he[-1]-he[0]) if cold else 0.;bath=eta*b;kappa=2+b+bath;T=T0*np.exp(-kappa*h)+b*Tr(mid)*vig.get(kappa,h,0);yn=np.array([y0[0]+dx,T]);"
b="""Cg=1+c.model.f_he+xm;nh=c.model.cosmology(np.expm1(-mid))[1];lam=nh*299792458.*sig_eff/H(mid)
   zt,it=vig.step(T0,b,h,Tr(l),Tr(r),Tb if cold else None,Cg,Cb,lam);T=zt[0]
   yn=np.array([y0[0]+dx,T]);"""
assert s.count(a)==1;s=s.replace(a,b)
a="rr,y,O=trial(dx,True);root=max(root,abs(rr));xm=(y0[0]+y[0])/2;bb=p.COMPTON_GAMMA_PER_T4_S_INV_K4*(Tr(mid)*3000)**4/H(mid)*xm/(1+xm+c.model.f_he);eta=6.5-5.0*(mid-he[0])/(he[-1]-he[0]) if cold else 0.;Tm=(y[1]+y0[1])/2;bath=eta*bb;kappa=2+bb+bath;Teq=bb*Tr(mid)/kappa;IT=Teq*h+(y0[1]-Teq)*vig.get(kappa,h,0);comp=bb*(Tr(mid)*h-IT);sink=bath*IT;ad=2*IT;terr=y[1]-y0[1]-comp+sink+ad"
b="""rr,y,O=trial(dx,True);root=max(root,abs(rr));xm=(y0[0]+y[0])/2;Cg=1+c.model.f_he+xm;bb=p.COMPTON_GAMMA_PER_T4_S_INV_K4*(Tr(mid)*3000)**4/H(mid)*xm/Cg;nh=c.model.cosmology(np.expm1(-mid))[1];lam=nh*299792458.*sig_eff/H(mid)
  zt,it=vig.step(y0[1],bb,h,Tr(l),Tr(r),Tb if cold else None,Cg,Cb,lam);assert abs(zt[0]-y[1])<1e-14
  IT=it[0];comp=bb*((Tr(l)+Tr(r))*h/2-IT);sink=lam*(IT-it[1]) if cold else 0.;ad=2*IT;terr=y[1]-y0[1]-comp+sink+ad;Tm=(y[1]+y0[1])/2
  oldTb=Tb;Tb=zt[1] if cold else Tb;ysb.append(Tb)"""
assert s.count(a)==1;s=s.replace(a,b)
a="energy_rows.append([w0,w1,wm*comp,wm*sink,wm*ad,chem,(w1-w0)-(wm*(comp-sink-ad)+chem)])"
b="""bath0=factor*Cb*oldTb if cold else 0.;bath1=factor*Cb*Tb if cold else 0.;bathad=2*factor*Cb*it[1] if cold else 0.;batherr=bath1-bath0-wm*sink+bathad
  energy_rows.append([w0,w1,wm*comp,wm*sink,wm*ad,chem,(w1-w0)-(wm*(comp-sink-ad)+chem),bath0,bath1,bathad,batherr,(w1+bath1-w0-bath0)-(wm*(comp-ad)+chem-bathad)])"""
assert s.count(a)==1;s=s.replace(a,b)
# Persist per-step records/checkpoint, no silent loss if interrupted.
s=s.replace("if i%32==0:print(kind,i,y.tolist(),mi,flush=True)","rows.append(dict(step=i,u=float(r),root=float(rr),min_positive=float(mm),x=float(y[0]),T=float(y[1]),Tb=float(Tb),H=float(H(r))))\n  if i%128==0 or i==N:\n   print(kind,i,y.tolist(),mi,flush=True);np.savez_compressed(D/(kind+'_PREFIX.npz'),u=he[:i+1],y=np.array(ys),last=A[i-1],limits=np.array(lims),Tb=np.array(ysb))\n  with (D/(kind+'_STEPS.jsonl')).open('a') as f:f.write(json.dumps(rows[-1],allow_nan=False)+'\\n')")
s=s.replace("rows=np.array(ys);o=dict","rows=np.array(ys);o=dict").replace("scope='actual 128-step cold bath with multi-edge affine completion and exact frozen damping moment from VigilODE, thermal energy budget including composition; external bath not autonomous cosmology'","sigma_eff_m2=sig_eff,Cb=Cb,physical_sha=sha(D/'PHYSICAL.npz'),scope='physical-clock absolute retarded HyRec; finite gas+controlled reservoir energy exchange if reservoir case; frozen coefficients and linearly varying reference Tr; reduced geometry, not full autonomous spectral E-B'")
s=s.replace("if not cold:\n  old=np.load(P/'r118c4r_onset_wide/SMALL_FD_0.npz');o['warm_gas_max_gap']=np.max(abs(rows-old['y']),axis=0).tolist();o['warm_last_relative']=rel(A[-1],old['last'])","")
s=s.replace("last=A[-1],limits=np.array(lims));","last=A[-1],limits=np.array(lims),Tb=np.array(ysb));").replace("main(sys.argv[1])","main(sys.argv[1],int(sys.argv[2]))")
(D/'absolute.py').write_text(s)
