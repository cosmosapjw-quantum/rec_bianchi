from pathlib import Path
D=Path(__file__).resolve().parent;V=D.parent/'r118c4v_finite_pair'
s=(V/'cold.py').read_text()
s=s.replace('from dataclasses import replace','from dataclasses import replace\nfrom feedback import Moments,kB,ev')
a=s.index('   if width==2:');b=s.index('\n   else:',a)
s=s[:a]+'''   if width==2:
    near=edge[:,1]-edge[:,0]==1;long=~near;M1=M[:,near];ld=np.longdouble
    Mi=np.rint(np.linalg.inv(M1)).astype(ld);assert np.array_equal(M1@Mi,np.eye(80))
    bb=b.astype(ld);g0=Mi@bb;sc0=scale[near].astype(ld);U=Mi@M[:,long].astype(ld);sc=scale[long].astype(ld)
    margin=float(np.min(g0/sc0));floor=min(1e-6,max(1e-9,-.1*margin))
    r=linprog(np.asarray(sc/b.sum(),float),A_ub=np.asarray(U*sc[None,:]/sc0[:,None],float),b_ub=np.asarray(g0/sc0-floor,float),bounds=(0,None),method='highs',options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9});assert r.success,(T,r.message)
    t=np.asarray(r.x,ld)*sc;g=np.zeros(len(edge),ld);g[long]=t;g[near]=g0-U@t
    assert np.min(g)>=0 and np.max(abs(M.astype(ld)@g/bb-1))<1e-11
    g=np.asarray(g,float);branch='width2_multi'
'''+s[b:]
s=s.replace('ratio=.4;thermal_rows=[]','ratio=.12;thermal_rows=[];vig=Moments();energy_rows=[]')
s=s.replace('eta=1.5-1.2*(mid-he[0])/(he[-1]-he[0])','eta=6.5-5.0*(mid-he[0])/(he[-1]-he[0])')
s=s.replace('T=T0+h*(b*(Tr(mid)-T0)-(2+bath)*T0)/(1+h*(2+b+bath)/2);yn=','kappa=2+b+bath;T=T0*np.exp(-kappa*h)+b*Tr(mid)*vig.get(kappa,h,0);yn=')
a=s.index('Tm=(y[1]+y0[1])/2;bath=eta*bb;thermal_rows.append')
b=s.index(';fr=1/np.expm1',a)
s=s[:a]+'''Tm=(y[1]+y0[1])/2;bath=eta*bb;kappa=2+bb+bath;Teq=bb*Tr(mid)/kappa;IT=Teq*h+(y0[1]-Teq)*vig.get(kappa,h,0);comp=bb*(Tr(mid)*h-IT);sink=bath*IT;ad=2*IT;terr=y[1]-y0[1]-comp+sink+ad
  thermal_rows.append([float(y[1]/Tr(r)),float(sink),float(terr)])
  factor=1.5*kB*3000/ev;w0=factor*(1+c.model.f_he+y0[0])*y0[1];w1=factor*(1+c.model.f_he+y[0])*y[1];wm=factor*(1+c.model.f_he+xm);chem=factor*Tm*(y[0]-y0[0]);energy_rows.append([w0,w1,wm*comp,wm*sink,wm*ad,chem,(w1-w0)-(wm*(comp-sink-ad)+chem)])'''+s[b:]
s=s.replace("thermal=np.array(thermal_rows).tolist(),scope=","thermal=np.array(thermal_rows).tolist(),energy_budget=np.array(energy_rows).tolist(),damped_calls=vig.calls,damped_refused=vig.refused,damped_width=vig.width,scope=")
s=s.replace("128-step cold-bath thermal owner with adaptive floor and exact affine nearest completion, fallback LP; not autonomous physical cosmology","actual 128-step cold bath with multi-edge affine completion and exact frozen damping moment from VigilODE, thermal energy budget including composition; external bath not autonomous cosmology")
(D/'cold_multi.py').write_text(s)
