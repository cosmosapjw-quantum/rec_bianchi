from pathlib import Path
D=Path(__file__).resolve().parent;P=D.parent/'r118c4t_paired_wide'
s=(P/'dynamic.py').read_text()
def ch(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b)
ch("from full import context,p,Map,L,mass,reconstruct","sys.path.insert(0,str(P/'r118c4t_paired_wide'));from full import context,p,Map,L,mass,reconstruct")
ch("cold=kind!='warm';ratio=.4","cold=kind!='warm';ratio=.4;thermal_rows=[]")
ch("T=ratio*Tr(u)*3000 if cold else yy[1]*3000","T=yy[1]*3000")
ch("T=ratio*Tr(r) if cold else T0+h*(b*(Tr(mid)-T0)-2*T0)/(1+h*(2+b)/2);","eta=1.5-1.2*(mid-he[0])/(he[-1]-he[0]) if cold else 0.;bath=eta*b;T=T0+h*(b*(Tr(mid)-T0)-(2+bath)*T0)/(1+h*(2+b+bath)/2);")
ch("rr,y,O=trial(dx,True);root=max(root,abs(rr));","rr,y,O=trial(dx,True);root=max(root,abs(rr));xm=(y0[0]+y[0])/2;bb=p.COMPTON_GAMMA_PER_T4_S_INV_K4*(Tr(mid)*3000)**4/H(mid)*xm/(1+xm+c.model.f_he);eta=1.5-1.2*(mid-he[0])/(he[-1]-he[0]) if cold else 0.;Tm=(y[1]+y0[1])/2;bath=eta*bb;thermal_rows.append([float(y[1]/Tr(r)),float(h*bath*Tm),float(y[1]-y0[1]-h*(bb*(Tr(mid)-Tm)-(2+bath)*Tm))]);")
ch("scope='actual 128-step retarded weak history; warm original thermal evolution, cold prescribed Tm/Tr=0.4 and evolving x; not physical autonomous cold history'","thermal=np.array(thermal_rows).tolist(),scope='128-step actual retarded owner with dynamical thermal midpoint and explicit external cold-bath cooling rate eta*Compton, eta ramps 1.5 to .3; not autonomous cosmological prediction'")
(D/'cold.py').write_text(s)
