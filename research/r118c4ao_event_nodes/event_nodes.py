"""Projection-free positive COM graph with physical quadrature-node photon stock."""
import numpy as np,math,json,hashlib,time,sys
from pathlib import Path
from scipy.constants import h,e,c
from scipy.linalg import cho_factor,cho_solve
from scipy.special import logsumexp
from scipy.optimize import brentq
D=Path(__file__).resolve().parent;P=D.parent/'r118c4am_cross_measure'
sys.path.insert(0,str(P));import cross_measure as cm
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def put(p,v):p.write_text(json.dumps(v,indent=2,allow_nan=False)+'\n')
def grid(pan,n):
 z,w=cm.PCC.leggauss(n);x=[];q=[]
 for a,b in pan:x.extend((a+b)/2+(b-a)*z/2);q.extend((b-a)*w/2)
 x=np.array(x);q=np.array(q);assert np.all(np.diff(x)>0) and min(q)>0
 return x,q
def moment_reconstruct(x,p,N,groups):
 """Maximum entropy relative to positive equilibrium measure, per-bin 0/1 moments."""
 out=np.empty_like(N);records=[]
 for k in np.unique(groups):
  j=np.flatnonzero(groups==k);a=x[j];v=N[j];m=math.fsum(v);mean=math.fsum(a*v)/m
  assert min(a)<mean<max(a) and m>0
  z=(a-a[0])/(a[-1]-a[0]);t=(mean-a[0])/(a[-1]-a[0]);lp=np.log(p[j])
  def w(lam):u=lp+lam*z;return np.exp(u-logsumexp(u))
  def fun(lam):return float(w(lam)@z-t)
  lam=brentq(fun,-1e5,1e5,xtol=1e-12);out[j]=m*w(lam)
  errn=abs(math.fsum(out[j])-m)/m;errm=abs(math.fsum(z*out[j])/m-t)
  assert max(errn,errm)<2e-12 and np.all(out[j]>0)
  records.append([int(k),len(j),m,mean,lam,errn,errm])
 return out,np.asarray(records)
def flow(C,x,y,a,b):
 F=C*(b[None,:]-a[:,None]);Q=(x[:,None]-y[None,:])*F
 return np.r_[F.sum(1),-F.sum(0)],math.fsum(F.ravel()),math.fsum(Q.ravel()),math.fsum(abs(F).ravel()),math.fsum(abs(Q).ravel())
def selftest():
 x=np.array([0.,.4,1.]);N=np.array([1.,2.,3.]);p=np.array([1.,1.,1.]);v,r=moment_reconstruct(x,p,N,np.zeros(3,int));assert np.all(v>0) and abs(v.sum()-N.sum())<1e-12 and abs(x@v-x@N)<1e-12
 C=np.array([[2.,3.],[4.,5.]]);x=np.array([-1.,0.]);y=np.array([1.,2.]);r,n,E,*_=flow(C,x,y,np.array([1.,2.]),np.array([3.,4.]));assert abs(r.sum())<1e-13 and abs(np.r_[x,y]@r-E)<1e-13
def main(lane):
 selftest();st=time.monotonic();p=D.parent/'r118c4ab_owner_decomposition';z=np.load(p/'OWNERS.npz');m=json.loads((p/'OWNERS.json').read_text());cm.set_state(m['Tm'],m['nHI_m3']);PCC=cm.PCC;nh=m['nH_m3']
 xn=(z['nu']-PCC.nu_abs)/PCC.dnu;sort=np.argsort(xn);xn=xn[sort];occ=z['total_occupation'][sort];assert min(occ)>0 and np.all(np.diff(xn)>0)
 an=occ*np.exp(PCC.beta*PCC.h*(PCC.nu_abs+PCC.dnu*xn))
 prev=np.load(cm.B/'r118c4ak_angular_goal/joint/state0/EVENT.npz');inter=prev['x8'][::8];lo,hi=inter[[0,-1]];assert (lo,hi)==(-21.25,21.25)
 left=xn[xn<lo][-3:];right=xn[xn>hi][:3];red=np.r_[(left[0]+left[1])/2,(left[1]+left[2])/2,lo];blue=np.r_[hi,(right[0]+right[1])/2,(right[1]+right[2])/2]
 x0=np.unique(np.r_[inter,xn[(xn>lo)&(xn<hi)]])
 # common interior partition = union of old two side partitions, one stock per node.
 xs=np.unique(np.r_[[q for v in cm.panels(x0,lo) for q in v],[q for v in cm.panels(x0,hi) for q in v]])
 ip=list(zip(xs[:-1],xs[1:]));nq=8 if lane=='coarse' else 16;mu,aw=cm.angular(cm.EX.LANES['reference']);x,wx=grid(ip,nq)
 # remove numerical-zero intervals arising from two floating partitions only if exact duplicates already removed; assert valid nodes.
 YY=[];WW=[];gids=[];G=[];rows=[];panel_count=0
 for side,edges in [('red',red),('blue',blue)]:
  face=lo if side=='red' else hi
  for si,(ol,oh) in enumerate(zip(edges[:-1],edges[1:])):
   shell=(2-si) if side=='red' else (si+1)
   op=cm.panels(np.unique(np.r_[ol,oh,xn[(xn>ol)&(xn<oh)]]),face)
   y,wy=grid(op,nq);C=np.zeros((len(x),len(y)))
   for i,(al,ah) in enumerate(ip):
    xt=x[i*nq:(i+1)*nq];wt=wx[i*nq:(i+1)*nq]
    for j,(bl,bh) in enumerate(op):
     ss=y[j*nq:(j+1)*nq];ws=wy[j*nq:(j+1)*nq];t=np.repeat(xt,nq);s=np.tile(ss,nq);wf=np.repeat(wt,nq)*np.tile(ws,nq);v=np.zeros_like(t)
     for k in range(0,len(mu),16):v+=aw[k:k+16]@cm.density(t[None,:],s[None,:],mu[k:k+16,None])
     W=v*wf/nh;assert np.all(W>=0) and np.isfinite(W).all()
     C[i*nq:(i+1)*nq,j*nq:(j+1)*nq]=W.reshape(nq,nq);panel_count+=1
   a,b=np.interp(x,xn,an),np.interp(y,xn,an);dv,nu,en,g,ge=flow(C,x,y,a,b);assert abs(math.fsum(dv))<1e-12*max(g,1e-300)
   ep=h*PCC.dnu/e;rows.append(dict(side=side,shell=shell,interval=[float(ol),float(oh)],inner_nodes=len(x),outer_nodes=len(y),mass_per_H_s=float(C.sum()),number_per_H_s=nu,energy_eV_H_s=en*ep,gross_energy_eV_H_s=ge*ep))
   print(lane,side,shell,'panels',panel_count,'seconds',time.monotonic()-st,flush=True)
   YY.append(y);WW.append(wy);G.append(C);gids.extend([35+len(YY)-1]*len(y))
 y=np.concatenate(YY);wy=np.concatenate(WW);C=np.concatenate(G,axis=1);xx=np.r_[x,y];w=np.r_[wx,wy];nu=PCC.nu_abs+PCC.dnu*xx;Pi=8*np.pi*PCC.dnu/PCC.c**3*nu*nu*np.exp(-PCC.beta*PCC.h*nu)*w/nh
 act=np.interp(xx,xn,an);N=Pi*act;scale=math.fsum(N);p=Pi/scale;n0=N/scale;ep=h*PCC.dnu/e
 A=C/scale;diag=np.r_[A.sum(1),A.sum(0)]/p;root=np.sqrt(p);R=A/(root[:len(x),None]*root[None,len(x):])
 H=np.diag(diag);H[:len(x),len(x):]=-R;H[len(x):,:len(x)]=-R.T
 assert np.max(abs(H@root))<1e-11*max(np.max(abs(diag))*np.max(root),1e-300)
 assert np.all(diag>=0);T=10/max(diag);e0=math.fsum(xx*n0);num0=math.fsum(n0)
 groups=np.r_[np.searchsorted(inter,x,side='right')-1,np.array(gids)]
 assert np.all((groups[:len(x)]>=0)&(groups[:len(x)]<35))
 out=dict(x=xx,wx=w,C=C,Pi=Pi,N0=N,activity=act,groups=groups,inner_count=len(x),energy_offset_eV=ep,scale=scale)
 led=[];ref=None
 # compare time integration with exact same positive graph.
 for steps in [4,8,16,32]:
  dt=T/steps;L=cho_factor(np.eye(len(xx))+dt*H,check_finite=False);nn=n0.copy();mat=0.;l=[]
  for i in range(steps):
   nxt=root*cho_solve(L,nn/root,check_finite=False);assert np.min(nxt)>0
   a=nxt[:len(x)]/p[:len(x)];b=nxt[len(x):]/p[len(x):];f,ni,en,gn,ge=flow(A,x,y,a,b)
   dm=dt*en;mat-=dm
   direct=math.fsum(xx*(nxt-nn));assert abs(direct-dm)<1e-10*max(abs(dm),1e-30)+1e-14
   l.append([math.fsum(nxt)-num0,math.fsum(xx*nxt)-e0+mat,float(nxt.min()),mat,ni,en])
   nn=nxt
  l=np.asarray(l);assert np.max(abs(l[:,0]))<5e-12 and np.max(abs(l[:,1]))<1e-10
  led.append(dict(steps=steps,seconds=T,photon_energy_change_eV_H=(math.fsum(xx*nn)-e0)*ep*scale,matter_energy_eV_H=mat*ep*scale,number_defect=float(np.max(abs(l[:,0]))),energy_balance_normalized=float(np.max(abs(l[:,1]))),min_photon_per_H=float(nn.min()*scale)))
  out[f'N{steps}']=nn*scale;out[f'ledger{steps}']=l
  if ref is not None:led[-1]['state_delta_L1_previous']=float(np.sum(abs(nn-ref)))
  ref=nn.copy()
 closures=[]
 for label,v in [('initial',n0),('final32',ref)]:
  rec,records=moment_reconstruct(xx,p,v,groups);a,b=v[:len(x)]/p[:len(x)],v[len(x):]/p[len(x):];aa,bb=rec[:len(x)]/p[:len(x)],rec[len(x):]/p[len(x):]
  _,n,en,gn,ge=flow(A,x,y,a,b);_,nr,er,_,_=flow(A,x,y,aa,bb)
  closures.append(dict(state=label,bins=len(records),node_count=len(xx),number_moment_max_relative=float(records[:,5].max()),centered_first_moment_max_absolute=float(records[:,6].max()),number_flux_relative=abs(nr-n)/max(gn,1e-300),energy_flux_relative=abs(er-en)/max(ge,1e-300),number_flux_per_H_s=n*scale,energy_flux_eV_H_s=en*ep*scale,compressed_energy_flux_eV_H_s=er*ep*scale))
  out[label+'_reconstructed_N']=rec*scale;out[label+'_bin_moments']=records
 np.savez_compressed(D/f'GRAPH_{lane}.npz',**out)
 put(D/f'GRAPH_{lane}.json',dict(lane=lane,rows=rows,nodes=len(xx),inner=len(x),panels=panel_count,max_exit_per_s=float(max(diag)),steps=led,closures=closures,source_sha=sha(D.parent/'r118c4ab_owner_decomposition'/'OWNERS.npz'),temperature=m['Tm'],neutral=m['nHI_m3'],nH=nh,raw_sha=sha(D/f'GRAPH_{lane}.npz'),seconds=time.monotonic()-st,scope='one physical native snapshot, common interior partition, actual quadrature nodes; frozen elastic crossing-only graph, photon number and separate physical matter energy ledger; two-moment entropy reconstruction, no native virtual-stock identity or live gas closure'))
 print(led,closures,flush=True)
if __name__=='__main__':main(sys.argv[1])
