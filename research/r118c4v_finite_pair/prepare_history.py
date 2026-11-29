from pathlib import Path
D=Path(__file__).resolve().parent;P=D.parent/'r118c4u_paired_atomic'
s=(P/'paired.py').read_text();a=s.index('def main(');s="from finite import *\nfrom numpy.polynomial.legendre import leggauss\nfrom limiter import analytic\n"+s[a:]
s=s.replace('def main(N=1773):','def main(N=256):')
s=s.replace("G=[];J=[]","G=[];J=[];stages=[]")
a=s.index('   f,o,df,do=pair(');b=s.index('  # Coupled small difference',a)
s=s[:a]+'''   f,o,_,_=pair(c,s,a,w,a,w,W[:,j],np.zeros_like(dW[:,j]),mass[:,j],0.,0.);F0+=f;O+=o
   stages.append((s,a,w,ap,wp,W[:,j],dW[:,j],mass[:,j]))
   _,_,gx,_=xjvp(s,ap,wp,W[0,j]+dW[0,j],mass[0,j]);_,_,gt,_,_,_=tjvp(c,s,ap,wp,W[0,j]+dW[0,j],yy[1]*3000,mass[0,j]);G.append([gx,gt/yy[1]])
'''+s[b:]
a=s.index('  # Newton on small root');b=s.index('  fr=',a)
s=s[:a]+'''  def actual(dx):
   tn=thermal(dx);yn=np.array([dx,tn]);F=0.;out=np.zeros((3,nr,314))
   for j,st in enumerate(stages):
    d=(1-j/2)*y+j/2*yn;_,_,f,o=pair(c,*st,d[0],d[1]*3000);F+=f;out+=o
   return dx-y[0]-h*F,yn,out
  dx=y[0]
  for _ in range(4):
   r0,yn,out=actual(dx);tn=yn[1];dm=(y[0]+dx)/2;dbx=sc*B/(2*(B+xm+dm)**2);b1=b0+sc*B*dm/((B+xm+dm)*(B+xm));dt=h*dbx*(Tr-T0-(tn+y[1])/2)/(1+h*(2+b1)/2);dx-=r0/(1-h*(G1[0]+G1[1]*dt))
  rr,yn,dO=actual(dx);maxres=max(maxres,abs(rr));assert abs(rr)<1e-25+1e-8*abs(dx-y[0]),(i,rr)
'''+s[b:]
s=s.replace('DA[i-1]=dc;y=yn;ys.append(y.copy())','DA[i-1]=dc;y=yn;ys.append(y.copy());\n  with (D/"STEPS.jsonl").open("a") as f:f.write(json.dumps(dict(step=i,root=float(rr),min_positive=float(mi),limiter_count=len(ls),state=(y/ep).tolist()),allow_nan=False)+"\\n")')
s=s.replace("scope='finite geometry/incident paired linear solve at fixed gas; gas response analytic linearization in separately represented tiny finite deviations; implicit paired x/T root and causal separate history; not exact full nonlinear paired rates'","scope='finite paired x,T, geometry and incident source coefficients, nonlinear small-variable root, fixed H and clocks; finite weak history, limiter branch linearization only if active'")
s=s.replace("else 1773)","else 256)")
(D/'history.py').write_text(s)
