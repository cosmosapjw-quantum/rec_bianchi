"""Physical COM crossing measure and two distinct conservative projections."""
import os,sys,math,json,hashlib,time
from pathlib import Path
import numpy as np
from scipy.constants import e,h,k,c
from scipy.special import kve
from coupling import coupling,matrix,coeff
D=Path(__file__).resolve().parent;R=D.parents[1];B=Path.home()/'worktrees/bass-r109-native-20261124/research'
sys.path.insert(0,str(R/'src'))
from full_bianchi_hyrec.recoil import pair_cell_conductance as PCC,exterior_interface as EX
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def put(p,v):p.write_text(json.dumps(v,indent=2,allow_nan=False)+'\n')
def set_state(T,neutral):
 PCC.T=T;PCC.nH=neutral;PCC.beta=1/(PCC.k*T);PCC.vD=math.sqrt(2*PCC.k*T/PCC.M);PCC.dnu=PCC.nu_int*PCC.vD/PCC.c
 PCC.theta=PCC.k*T/(PCC.M*PCC.c**2);PCC.zeta=1/PCC.theta;PCC.scaledK2=float(kve(2,PCC.zeta))
 if not np.isfinite(PCC.scaledK2) or PCC.scaledK2<=0:
  z=PCC.zeta;PCC.scaledK2=math.sqrt(math.pi/(2*z))*(1+15/(8*z)+105/(128*z*z)-945/(3072*z**3))
 PCC.const_exact=neutral*PCC.c*PCC.sigT*PCC.area_int*PCC.h*PCC.dnu/(PCC.M*PCC.c**2)
 PCC.const_base=neutral*PCC.c*PCC.sigT*PCC.area_abs*PCC.h*PCC.dnu/(PCC.M*PCC.c**2)
def angular(par):
 z,w=PCC.leggauss(par['ob']);q=.5*np.sqrt(.005)*(z+1);qw=.5*np.sqrt(.005)*w
 z,w=PCC.leggauss(par['om']);m=.5*(.999+.99)*z+.5*(.999-.99);mw=.25*(.999+.99)*w
 z,w=PCC.leggauss(par['of']);t=.5*np.sqrt(.001)*(z+1);tw=.5*np.sqrt(.001)*w
 mu=np.r_[-1+2*q*q,m,1-t*t];aw=np.r_[2*q*qw,mw,t*tw]*.75*(1+mu*mu)
 assert abs(aw.sum()-1)<1e-12 and min(aw)>0
 return mu,aw
def density(t,s,mu):
 nt=PCC.nu_abs+PCC.dnu*t;ns=PCC.nu_abs+PCC.dnu*s
 v=PCC.const_exact*np.exp(-PCC.beta*PCC.h*ns+PCC.logSmj(ns,nt,mu))*ns*nt*PCC.exact_amp2(ns,nt,mu,amplitude_lane='full')
 assert np.isfinite(v).all() and np.all(v>=0)
 return v*(8*np.pi*PCC.dnu/PCC.c**3)
def hat(x,z):
 j=np.searchsorted(x,z,side='right')-1;j=np.clip(j,0,len(x)-2);p=(z-x[j])/(x[j+1]-x[j]);assert np.min(p)>=-1e-13 and np.max(p)<=1+1e-13
 assert np.max(abs((1-p)*x[j]+p*x[j+1]-z))<1e-12
 return j,p
def panels(edges,face):
 x=[]
 for a,b in zip(edges[:-1],edges[1:]):
  gap=min(abs(a-face),abs(b-face));width=.5 if gap<1 else 1. if gap<4 else 2.
  n=max(1,int(math.ceil((b-a)/width)))
  x.extend(zip(np.linspace(a,b,n+1)[:-1],np.linspace(a,b,n+1)[1:]))
 return x
def projection(x,y,actx,acty,xt,xs,w):
 i,p=hat(x,xt);j,q=hat(y,xs)
 ax=(1-p)*actx[i]+p*actx[i+1];ay=(1-q)*acty[j]+q*acty[j+1];F=w*(ay-ax)
 N=len(x);M=len(y)
 C=np.zeros(N*M)
 # tensor product hats give positive pair weights and exact partition of unity.
 for ii,px in [(i,1-p),(i+1,p)]:
  for jj,py in [(j,1-q),(j+1,q)]:
   C+=np.bincount(ii*M+jj,weights=w*px*py,minlength=N*M)
 di=np.bincount(i,weights=F*(1-p),minlength=N)+np.bincount(i+1,weights=F*p,minlength=N)
 do=-(np.bincount(j,weights=F*(1-q),minlength=M)+np.bincount(j+1,weights=F*q,minlength=M))
 return C.reshape(N,M),di,do,float(math.fsum(F)),float(math.fsum((xt-xs)*F)),float(math.fsum(abs(F))),float(math.fsum(abs((xt-xs)*F)))
def main(lane):
 st=time.monotonic();p=D.parent/'r118c4ab_owner_decomposition';z=np.load(p/'OWNERS.npz');meta=json.loads((p/'OWNERS.json').read_text())
 set_state(meta['Tm'],meta['nHI_m3']);nh=meta['nH_m3'];xn=(z['nu']-PCC.nu_abs)/PCC.dnu
 sort=np.argsort(xn);xn=xn[sort];occ=z['total_occupation'][sort];assert np.all(np.diff(xn)>0) and min(occ)>0
 an=occ*np.exp(PCC.beta*PCC.h*(PCC.nu_abs+PCC.dnu*xn));assert np.isfinite(an).all()
 prev=np.load(B/'r118c4ak_angular_goal/joint/state0/EVENT.npz');inter=prev['x8'][::8];lo,hi=inter[[0,-1]];assert (lo,hi)==(-21.25,21.25)
 left=xn[xn<lo][-3:];right=xn[xn>hi][:3];assert len(left)==len(right)==3
 # Native Voronoi boundaries; clip the cell touching the interface. The two external cells are explicitly represented.
 side_edges={'red':np.r_[(left[0]+left[1])/2,(left[1]+left[2])/2,lo],'blue':np.r_[hi,(right[0]+right[1])/2,(right[1]+right[2])/2]}
 assert all(np.all(np.diff(v)>0) for v in side_edges.values())
 bins={'red':[int(np.where(xn==left[1])[0][0]),int(np.where(xn==left[2])[0][0])],'blue':[int(np.where(xn==right[0])[0][0]),int(np.where(xn==right[1])[0][0])]}
 # Fixed partition common to both orders, refined at actual native interpolation knots and interface.
 levels=[8,16,32];par=EX.LANES['production' if lane=='coarse' else 'reference'];nq=8 if lane=='coarse' else 16
 mu,aw=angular(par);g,gw=PCC.leggauss(nq)
 factor=h*PCC.dnu/e/nh
 results=[];raw={};panel_count=0;max_recip=0.;rec_num=0.;rec_den=0.
 for side,edge in side_edges.items():
  face=lo if side=='red' else hi
  x0=np.unique(np.r_[inter,xn[(xn>lo)&(xn<hi)]])
  ip=panels(x0,face)
  for shell,(ol,oh) in enumerate(zip(edge[:-1],edge[1:])):
   xo=np.unique(np.r_[ol,oh,xn[(xn>ol)&(xn<oh)]])
   op=panels(xo,face)
   kshell=1 if (shell==1 if side=='red' else shell==0) else 2
   xs={n:np.unique((inter[:-1,None]+np.diff(inter)[:,None]*np.arange(n+1)/n).ravel()) for n in levels}
   # For exterior hats, use the actual native-cell interval; duplicate interface endpoint is one-sided.
   ys={n:np.linspace(ol,oh,n+1) for n in levels}
   ac={n:(np.interp(xs[n],xn,an),np.interp(ys[n],xn,an)) for n in levels}
   C={n:np.zeros((len(xs[n]),len(ys[n]))) for n in levels};di={n:np.zeros(len(xs[n])) for n in levels};do={n:np.zeros(len(ys[n])) for n in levels}
   agg={n:np.zeros(4,dtype=np.longdouble) for n in levels};nat=np.zeros(5,dtype=np.longdouble)
   alt={n:{k:np.zeros_like(C[n]) for k in ['clip','min','max']} for n in levels};basis={n:np.zeros(len(xs[n])+len(ys[n])) for n in levels};feas={n:np.zeros(5,dtype=np.longdouble) for n in levels}
   for al,ah in ip:
    xt=(al+ah)/2+(ah-al)*g/2;wt=(ah-al)*gw/2
    for bl,bh in op:
     ss=(bl+bh)/2+(bh-bl)*g/2;ws=(bh-bl)*gw/2
     t=np.repeat(xt,nq);s=np.tile(ss,nq);wf=np.repeat(wt,nq)*np.tile(ws,nq)
     v=np.zeros_like(t)
     for m in range(0,len(mu),16):v+=aw[m:m+16]@density(t[None,:],s[None,:],mu[m:m+16,None])
     W=v*wf;assert np.isfinite(W).all() and min(W)>=0
     # Sample direct reversed orientation; positive stored measure is not silently symmetrized.
     ids=np.array([0,len(t)//2,len(t)-1]);mids=np.array([0,len(mu)//2,len(mu)-1]);v0=density(t[ids][None,:],s[ids][None,:],mu[mids,None]);v1=density(s[ids][None,:],t[ids][None,:],mu[mids,None])
     gross=np.maximum(v0,v1);good=gross>max(float(gross.max())*1e-20,1e-300)
     if np.any(good):max_recip=max(max_recip,float(np.max(abs(v0[good]-v1[good])/gross[good])))
     rec_num+=float(np.sum(abs(v0-v1)));rec_den+=float(np.sum(gross))
     F=W*(np.interp(s,xn,an)-np.interp(t,xn,an));dx=t-s
     nat+=np.array([math.fsum(W),math.fsum(F),math.fsum(dx*F),math.fsum(abs(F)),math.fsum(abs(dx*F))],np.longdouble)
     for n in levels:
      vv,a,b,*row=projection(xs[n],ys[n],*ac[n],t,s,W);C[n]+=vv;di[n]+=a;do[n]+=b;agg[n]+=np.asarray(row,np.longdouble)
      x,y=xs[n],ys[n];aa,bb=ac[n];i,p0=hat(x,t);j,q0=hat(y,s);N,M=len(x),len(y);p0=np.clip(p0,0,1);q0=np.clip(q0,0,1)
      dx=x[i+1]-x[i];dy=y[j+1]-y[j];da=aa[i+1]-aa[i];db=bb[j+1]-bb[j]
      prod,clip,rmin,rmax,loss,kk=coupling(p0,q0,dx,dy,da,db)
      for label,rr in [('clip',clip),('min',rmin),('max',rmax)]:alt[n][label]+=matrix(i,j,p0,q0,rr,W,N,M)
      # Basis response for direct energy, independent of snapshot activity.
      t_s=t-s;v=W*t_s
      basis[n][:N]-=np.bincount(i,weights=v*(1-p0),minlength=N)+np.bincount(i+1,weights=v*p0,minlength=N)
      basis[n][N:]+=np.bincount(j,weights=v*(1-q0),minlength=M)+np.bincount(j+1,weights=v*q0,minlength=M)
      defect=kk*(clip-prod)-loss;lo0=kk*(rmin-prod)-loss;hi0=kk*(rmax-prod)-loss
      feasible=(lo0<=0)&(hi0>=0);feas[n]+=np.array([math.fsum(W),math.fsum(W[feasible]),math.fsum(abs(W*defect)),math.fsum(W*lo0),math.fsum(W*hi0)],np.longdouble)
     panel_count+=1
   vrow=[]
   for n in levels:
    x,y=xs[n],ys[n];a,b=ac[n];g0=C[n]*(b[None,:]-a[:,None]);gd=g0.sum(1);go=-g0.sum(0)
    num=float(math.fsum(di[n]));outside=float(math.fsum(do[n]));en=float(math.fsum(x*di[n])+math.fsum(y*do[n]))
    dnum,den,gn,ge=map(float,agg[n]);gnum=float(math.fsum(gd));gen=float(math.fsum(x*gd)+math.fsum(y*go))
    assert abs(num+outside)<1e-10*max(gn,1e-300) and abs(num-dnum)<1e-10*max(gn,1e-300)
    assert abs(en-den)<1e-10*max(ge,1e-300)
    assert abs(gnum-dnum)<1e-10*max(gn,1e-300)
    assert np.all(C[n]>=0) and abs(float(C[n].sum())-float(nat[0]))<1e-10*max(float(nat[0]),1e-300)
    assert np.max(abs(C[n]*(np.ones(len(y))[None,:]-np.ones(len(x))[:,None])))==0
    vrow.append(dict(n=n,inside_nodes=len(x),outer_nodes=len(y),number_direct_per_H_s=dnum/nh,number_graph_per_H_s=gnum/nh,number_balance_relative=abs(num+outside)/max(gn,1e-300),energy_direct_eV_H_s=den*factor,energy_deposit_eV_H_s=en*factor,energy_graph_eV_H_s=gen*factor,energy_projection_error_eV_H_s=(gen-den)*factor,energy_projection_gross_relative=abs(gen-den)/max(ge,1e-300),activity_interp_energy_difference_eV_H_s=(den-float(nat[2]))*factor,activity_interp_number_difference_per_H_s=(dnum-float(nat[1]))/nh,mass_relative=abs(float(C[n].sum())-float(nat[0]))/max(float(nat[0]),1e-300)))
    tag=f'{side}_{kshell}_{n}';raw.update({tag+'_C':C[n],tag+'_inside_x':x,tag+'_outside_x':y,tag+'_inside_activity':a,tag+'_outside_activity':b,tag+'_direct_in':di[n],tag+'_direct_out':do[n]})
    act=np.r_[a,b];target=den;dc=basis[n];assert abs(float(dc@act)-target)<1e-9*max(ge,1e-300)
    def energy(Q):return math.fsum(((x[:,None]-y[None,:])*Q*(b[None,:]-a[:,None])).ravel())
    L,U=alt[n]['min'],alt[n]['max'];el,eu=energy(L),energy(U);assert el<=eu+1e-10*max(ge,1e-300)
    lam=float(np.clip((target-el)/(eu-el),0,1)) if eu>el else 0.
    alt[n]['global']=(1-lam)*L+lam*U;out={};mass=float(C[n].sum());den0=max(ge,1e-300);base_coeff=coeff(x,y,C[n])
    for label,Q in alt[n].items():
     assert np.min(Q)>=0 and np.isfinite(Q).all()
     marginal=max(float(np.sum(abs(Q.sum(0)-C[n].sum(0)))),float(np.sum(abs(Q.sum(1)-C[n].sum(1)))))/max(mass,1e-300);assert marginal<1e-12
     F=Q*(b[None,:]-a[:,None]);number=math.fsum(F.ravel());assert abs(number-dnum)<1e-9*max(gn,1e-300)
     en0=energy(Q);cv=coeff(x,y,Q);assert abs(float(cv@act)-en0)<1e-9*max(ge,1e-300)
     out[label]=dict(energy_eV_H_s=en0*factor,error_gross_relative=abs(en0-target)/den0,marginal_relative=marginal,number_relative=abs(number-dnum)/max(gn,1e-300),all_activity_coeff_relative=float(np.linalg.norm(cv-dc)/max(np.linalg.norm(dc),1e-300)))
     raw[tag+'_'+label]=Q
    raw[tag+'_direct_coeff']=dc;raw[tag+'_product_coeff']=base_coeff
    vrow[-1].update(coupling=out,shell_global_feasible=bool(el<=target<=eu),global_mix=lam,minimum_energy_eV_H_s=el*factor,maximum_energy_eV_H_s=eu*factor,eventwise_feasible_mass_fraction=float(feas[n][1]/max(feas[n][0],1e-300)),eventwise_clipped_gross_defect_eV_H_s=float(feas[n][2])*factor,product_all_activity_coeff_relative=float(np.linalg.norm(base_coeff-dc)/max(np.linalg.norm(dc),1e-300)))
   idx=bins[side][shell];results.append(dict(side=side,shell=kshell,interval=[float(ol),float(oh)],native_index_sorted=idx,native_index_original=int(sort[idx]),native_center=float(xn[idx]),panels=len(ip)*len(op),mass_density_per_s=float(nat[0]),number_per_H_s=float(nat[1])/nh,energy_eV_H_s=float(nat[2])*factor,gross_number_per_H_s=float(nat[3])/nh,gross_energy_eV_H_s=float(nat[4])*factor,projection=vrow))
   print(lane,side,kshell,'panels',panel_count,'elapsed',time.monotonic()-st,flush=True)
 np.savez_compressed(D/f'COUPLING_{lane}.npz',**raw)
 put(D/f'COUPLING_{lane}.json',dict(lane=lane,order=nq,angular=par,temperature=meta['Tm'],neutral=meta['nHI_m3'],nh=nh,source_sha=sha(p/'OWNERS.npz'),source_meta_sha=sha(p/'OWNERS.json'),nu0=PCC.nu_abs,dnu=PCC.dnu,rows=results,raw_swap_max_sample_relative=max_recip,raw_swap_gross_relative=rec_num/max(rec_den,1e-300),panels=panel_count,seconds=time.monotonic()-st,raw_sha=sha(D/f'COUPLING_{lane}.npz'),scope='actual C4AM snapshot and identical fine event quadrature; fixed marginal correlated positive hat coupling, eventwise clipped and shell-global energy range; no live integration or universal moment claim.'))
if __name__=='__main__':main(sys.argv[1])
