"""Actual C4AV source/graph, positive reference-matched dynamic alternatives."""
from pathlib import Path
import numpy as np,json,math,hashlib,time,sys
from scipy.constants import h,k as k_B,c,e
from scipy.linalg import solve,eigh
from dynamics import force_stock,prep,factor,delta_from_prepared,frozen_delta
D=Path(__file__).resolve().parent;V=D.parent/'r118c4av_weighted_bath';G=D.parent/'r118c4ao_event_nodes'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def put(p,v):p.write_text(json.dumps(v,indent=2,allow_nan=False)+'\n')
def inputs():
 z=np.load(V/'STUDY.npz');g=np.load(G/'GRAPH_fine.npz');cap=np.load(V/'CAPTURE.npz');meta=json.loads((V/'RESULT.json').read_text())
 assert meta['raw_sha']==sha(V/'STUDY.npz') and meta['capture_sha']==sha(V/'CAPTURE.npz')
 m=int(g['inner_count']);xx=g['x'];ep=float(g['energy_offset_eV']);scale=float(g['scale']);p=z['Pi']/scale;a=z['activity'];ts=z['time_s'];n0=z['N0']
 u,xi,T,H,nh,Tr=cap['clock'].T;eta=1-xi;w=g['wx'];knots=[0,63,127];C={}
 for j in knots:
  f=V/f'KNOT_{j+1}.npz';b=json.loads(f.with_suffix('.json').read_text());knot=np.load(f)
  assert b['raw_sha']==sha(f) and b['capture_sha']==meta['capture_sha'] and np.array_equal(knot['x'],xx)
  C[j]=knot['C']/scale/eta[j]
 nu=np.load(V/'KNOT_1.npz')['nu'];d0=ep*e/h
 pi_check=np.array([8*np.pi*d0/c**3*nu**2*np.exp(-h*nu/(k_B*t))*w/nn/scale for t,nn in zip(T,nh)])
 assert np.max(abs(pi_check-p)/p)<2e-14
 assert np.max(abs(p[0,:m]*a[0,:m]-n0))<1e-13
 assert (p>0).all() and (a>0).all() and np.all(np.diff(T)<0) and np.all(np.diff(ts)>0)
 return m,xx,ep,scale,ts,T,eta,nh,nu,w,d0,p,a,C,knots,n0,meta
def main():
 start=time.monotonic()
 m,xx,ep,scale,ts,T,eta,nh,nu,w,d0,p,a,C,knots,n0,meta=inputs();x,y=xx[:m],xx[m:];dx=x[:,None]-y[None,:]
 raw={};rows=[];fixed=[];modes=['additive','multiplicative','turnover'];labels=[(lam,mode) for lam in [1.,10.,100.,1000.] for mode in modes];nl=len(labels);pi_guard=0.;inc_count=0;dec_count=0
 H=np.load(V/'CAPTURE.npz')['clock'][:,3]
 widths=np.where(y<0,w[m:][y<0].sum(),w[m:][y>0].sum())*d0
 def kernel(temp,neutral):
  j=int(np.clip(np.searchsorted(-T[knots],-temp)-1,0,len(knots)-2));l,r=knots[j:j+2];f=(temp-T[l])/(T[r]-T[l]);assert -1e-12<=f<=1+1e-12
  return neutral*((1-f)*C[l]+f*C[r])
 for sub in [1,2,4]:
  nout=a.shape[1]-m
  ui=np.repeat(n0[None,:],nl,axis=0);vo=np.array([lam*p[0,m:]*a[0,m:] for lam,mode in labels])
  origN=np.sum(ui,axis=1)+np.sum(vo,axis=1);origE=ui@x+vo@y
  ref0=p[0,m:]*a[0,m:];fN=np.zeros(nl);fU=np.zeros(nl);J=np.zeros(nl);gn=np.zeros(nl);gu=np.zeros(nl);maxres=np.zeros((nl,5));led=[]
  ufix=n0.copy();jfix=0.;pos=0.
  for i in range(1,len(ts)):
   dt=(ts[i]-ts[i-1])/sub
   for j in range(1,sub+1):
    f=j/sub;temp=(1-f)*T[i-1]+f*T[i];neutral=(1-f)*eta[i-1]+f*eta[i];density=(1-f)*nh[i-1]+f*nh[i];act=(1-f)*a[i-1]+f*a[i]
    if j==sub:pi=p[i]
    else:pi=8*np.pi*d0/c**3*nu**2*np.exp(-h*nu/(k_B*temp))*w/density/scale
    pi_mid=np.exp((1-f)*np.log(p[i-1])+f*np.log(p[i]));relpi=float(np.max(abs(pi/pi_mid-1)));pi_guard=max(pi_guard,relpi);assert relpi<1e-6,(sub,i,j,relpi)
    ref=pi[m:]*act[m:];mat=kernel(temp,neutral);assert (mat>=0).all() and (ref>0).all()
    inc_count+=int(np.sum(ref>ref0));dec_count+=int(np.sum(ref<ref0));hubble=(1-f)*H[i-1]+f*H[i];survival=np.exp(-dt*hubble*nu[m:]/widths)
    di,X,K=prep(mat,pi[:m],dt)
    ufix=(pi[:m]/di)*(ufix+X@act[m:]);jfix+=float(np.sum(dx*X*(act[m:][None,:]-ufix[:,None]/pi[:m,None])))
    # Two independent positive driver maps agree exactly on observed reference stock.
    for ilam,lam in enumerate([1.,10.,100.,1000.]):
     q=lam*pi[m:];F=factor(q,di,X,K)
     for imode,mode in enumerate(modes):
      b=len(modes)*ilam+imode;old=vo[b].copy();rr0=lam*ref0;rr=lam*ref
      v=force_stock(old,rr0,rr,mode,survival)
      assert np.max(abs(force_stock(rr0,rr0,rr,mode,survival)-rr)/rr)<1e-14
      force=v-old;fN[b]+=math.fsum(force);fU[b]+=float(y@force)
      u=ui[b];du,dv=delta_from_prepared(pi[:m],q,u,v,di,X,F)
      up=u+du;vp=v+dv;assert (up>0).all() and (vp>0).all()
      # direct departure and edge flux independent evaluation.
      flux=X*((v[None,:]/q[None,:]-u[:,None]/pi[:m,None])+(dv[None,:]/q[None,:]-du[:,None]/pi[:m,None]))
      absflux=float(abs(flux).sum());Eflux=float(np.sum(dx*flux));Edir=float(x@du+y@dv)
      Ndef=abs(math.fsum(du)+math.fsum(dv));Udef=abs(Eflux-Edir)
      grossE=float(np.sum(abs(dx*flux)));assert Ndef<=1e-10*max(absflux,1e-30) and Udef<=1e-9*max(grossE,1e-30),(sub,i,j,lam,mode,Ndef,Udef,absflux,grossE)
      node=max(np.sum(abs(du-flux.sum(1))),np.sum(abs(dv+flux.sum(0))))/max(absflux,1e-30);assert node<1e-9
      J[b]+=Edir;gn[b]+=absflux+float(abs(force).sum());gu[b]+=grossE+float(abs(y*force).sum())
      if i==1 and j==1:
       M=np.block([[np.diag(di),-X],[-X.T,np.diag(q+X.sum(0))]])
       full=solve(M,np.r_[u,v],assume_a='pos')*np.r_[pi[:m],q]
       parity=float(np.linalg.norm(np.r_[up,vp]-full)/np.linalg.norm(full));assert parity<1e-10
      else:parity=0.
      maxres[b]=np.maximum(maxres[b],[Ndef/max(absflux,1e-30),Udef/max(grossE,1e-30),node,parity,float(np.max(abs(force_stock(rr0,rr0,rr,mode,survival)-rr)/rr))])
      ui[b]=up;vo[b]=vp
    ref0=ref
    led.append(np.c_[np.sum(ui,axis=1),np.sum(vo,axis=1),ui@x+vo@y,fN,fU,J,gn,gu])
  led=np.asarray(led);Jfix=jfix*ep*scale
  target=next(v['recoil_eV_H'] for v in meta['temporal'] if v['sub']==sub);assert abs(Jfix-target)<1e-18,(sub,Jfix,target)
  fixed.append(dict(sub=sub,recoil_eV_H=Jfix,positive=bool((ufix>0).all())))
  for b,(lam,mode) in enumerate(labels):
   Nerr=float(np.max(abs(led[:,b,0]+led[:,b,1]-origN[b]-led[:,b,3])));Uerr=float(np.max(abs(led[:,b,2]-origE[b]-led[:,b,4]-led[:,b,5])))
   # cumulative physical stocks include large baseline; check against cumulative gross plus initial stock.
   assert Nerr<1e-11*max(origN[b]+gn[b],1e-30) and Uerr<1e-10*max(abs(origE[b])+gu[b],1e-30)
   rows.append(dict(sub=sub,capacity=lam,mode=mode,recoil_eV_H=float(J[b]*ep*scale),fixed_bath_eV_H=Jfix,relative_recoil_difference=float(abs(J[b]*ep*scale-Jfix)/abs(Jfix)),source_N_photons_H=float(fN[b]*scale),source_offset_energy_eV_H=float(fU[b]*ep*scale),outer_relative_L1=float(np.sum(abs(vo[b]-lam*ref))/np.sum(lam*ref)),inner_relative_L1=float(np.sum(abs(ui[b]-ufix))/np.sum(ufix)),cumulative_N_defect_scaled=Nerr,cumulative_U_defect_scaled=Uerr,stage_N_rel=float(maxres[b,0]),stage_U_rel=float(maxres[b,1]),stage_node_rel=float(maxres[b,2]),dense_first_step_rel=float(maxres[b,3]),no_cross_rel=float(maxres[b,4])))
  raw[f'sub{sub}_ledger']=led;raw[f'sub{sub}_inner']=ui;raw[f'sub{sub}_outer']=vo;raw[f'sub{sub}_fixed']=ufix
  print('DYNAMIC',sub,[(r['capacity'],r['mode'],r['relative_recoil_difference']) for r in rows if r['sub']==sub],flush=True)
 np.savez_compressed(D/'DYNAMIC.npz',**raw)
 put(D/'DYNAMIC.json',dict(scope='Conditional reciprocal cross-only dynamic exterior, fixed actual frequency chart and prescribed AV source/gas clock; two positive reference-matched forcing maps are alternative unresolved owner models, not physical native return',source_sha=sha(V/'STUDY.npz'),capture_sha=sha(V/'CAPTURE.npz'),knot_hashes={str(j+1):sha(V/f'KNOT_{j+1}.npz') for j in knots},duration_s=float(ts[-1]),stage_pi_log_chord_max_relative=pi_guard,reference_increment_counts=dict(increase=inc_count,decrease=dec_count),turnover='extra conditional retention exp(-dt H nu / band_width), physical redshift crossing scale only, not retarded owner response',outer_band_width_hz=widths[[0,-1]].tolist(),rows=rows,fixed=fixed,raw_sha=sha(D/'DYNAMIC.npz'),seconds=time.monotonic()-start))
def frozen():
 start=time.monotonic();m,xx,ep,scale,*_=inputs()
 f=V/'KNOT_1.npz';z=np.load(f);C=z['C']/scale;P=z['Pi']/scale;A=z['activity'];x,y=xx[:m],xx[m:];pi=P[:m];base=P[m:];rows=[];raw={}
 for lam in [1.,100.]:
  q=lam*base;w=np.r_[pi,q];a,b=A[:m],A[m:];n=w*A
  horizon=10/max(float(np.max(C.sum(1)/pi)),float(np.max(C.sum(0)/q)))
  K=np.block([[-np.diag(C.sum(1)),C],[C.T,-np.diag(C.sum(0))]])
  L=K/w[None,:];flux=C*(b[None,:]-a[:,None]);F0=np.r_[flux.sum(1),-flux.sum(0)]
  force_res=float(np.linalg.norm(L@n-F0)/max(np.linalg.norm(F0),1e-300))
  sq=np.sqrt(w);H=K/(sq[:,None]*sq[None,:])
  t=time.monotonic();de=frozen_delta(H,n/sq,horizon,F0/sq)*sq;exp_s=time.monotonic()-t
  # independent symmetric eigensolve of the same finite frozen operator, phi1 via expm1.
  t=time.monotonic();ev,VV=eigh(H*horizon,check_finite=False);phi=np.ones_like(ev);mask=abs(ev)>1e-13;phi[mask]=np.expm1(ev[mask])/ev[mask];phi[~mask]=1+ev[~mask]/2
  alt=sq*(VV@(phi*(VV.T@(horizon*F0/sq))));eig_s=time.monotonic()-t
  parity=float(np.linalg.norm(de-alt)/max(np.linalg.norm(de),1e-300));assert parity<1e-10,(lam,parity)
  assert (n+de>0).all() and abs(math.fsum(de))<1e-10*max(math.fsum(abs(de)),1e-30)
  J=float(xx@de*ep*scale);assert J!=0
  raw[f'l{int(lam)}_exp_delta']=de;raw[f'l{int(lam)}_eig_delta']=alt;raw[f'l{int(lam)}_ev']=ev
  for steps in [8,16,32,64]:
   dt=horizon/steps;di,X,Q=prep(C,pi,dt);FF=factor(q,di,X,Q);du=np.zeros_like(a);dv=np.zeros_like(b);timer=time.monotonic()
   for j in range(steps):
    # constant initial activity forcing, unknown total departure at end.
    f0=X*(b[None,:]-a[:,None]);ri=du+f0.sum(1);ro=dv-f0.sum(0)
    from scipy.linalg import cho_solve
    db=cho_solve(FF,ro+X.T@(ri/di),check_finite=False);da=(ri+X@db)/di;du=pi*da;dv=q*db
   dboth=np.r_[du,dv];assert (n+dboth>0).all() and abs(math.fsum(dboth))<1e-10*max(math.fsum(abs(dboth)),1e-30)
   Jbe=float(xx@dboth*ep*scale);rows.append(dict(capacity=lam,steps=steps,horizon_s=horizon,exp_recoil_eV_H=J,BE_recoil_eV_H=Jbe,BE_relative_error=abs(Jbe-J)/abs(J),exp_eig_relative=parity,force_relative=force_res,exp_wall_s=exp_s,eig_wall_s=eig_s,BE_loop_wall_s=time.monotonic()-timer,max_eigen=float(ev.max()),min_stock=float((n+de).min()),N_relative=float(abs(math.fsum(de))/max(math.fsum(abs(de)),1e-30))))
   raw[f'l{int(lam)}_BE{steps}_delta']=dboth
  print('FROZEN',lam,[(r['steps'],r['BE_relative_error']) for r in rows if r['capacity']==lam],flush=True)
 np.savez_compressed(D/'FROZEN.npz',**raw);put(D/'FROZEN.json',dict(scope='Exact-in-time finite frozen reciprocal collision graph reference using augmented exponential departure, independent symmetric eig phi1 comparison; no live owner',rows=rows,knot_sha=sha(f),raw_sha=sha(D/'FROZEN.npz'),seconds=time.monotonic()-start))
if __name__=='__main__':main() if sys.argv[1]=='dynamic' else frozen()
