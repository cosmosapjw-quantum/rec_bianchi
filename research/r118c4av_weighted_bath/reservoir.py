"""Frozen reciprocal finite exterior reservoir. Separate physical closure experiment."""
from pathlib import Path
import numpy as np,json,math,time,hashlib
from scipy.linalg import cho_factor,cho_solve,solve
D=Path(__file__).resolve().parent
def factor(C,pi,po,dt):
    di=pi+dt*C.sum(1);do=po+dt*C.sum(0)
    X=dt*C;S=np.diag(do)-(X.T/di)@X
    assert np.max(abs(S-S.T))<1e-12*np.max(abs(S))
    return di,X,cho_factor(S,lower=True,check_finite=True)
def schur_step(C,pi,po,dt,a,b,fac=None):
    di,X,F=factor(C,pi,po,dt) if fac is None else fac
    y=cho_solve(F,po*b+X.T@(pi*a/di),check_finite=False)
    x=(pi*a+X@y)/di
    return x,y
def increment_step(pi,po,dt,da,db,F0,fac):
    """Solve for departures from the same initial state; avoid subtracting large stocks."""
    di,X,F=fac
    ri=pi*da+dt*F0.sum(1);ro=po*db-dt*F0.sum(0)
    y=cho_solve(F,ro+X.T@(ri/di),check_finite=False)
    x=(ri+X@y)/di
    return x,y
def main():
    z=np.load(D/'KNOT_1.npz');G=np.load(D.parent/'r118c4ao_event_nodes/GRAPH_fine.npz');m=int(G['inner_count']);C=z['C'];P=z['Pi'];A=z['activity'];x=z['x'];ep=float(G['energy_offset_eV'])
    pi,po=P[:m],P[m:];a0,b0=A[:m],A[m:];assert (pi>0).all() and (po>0).all() and (A>0).all()
    horizon=10/max(float(np.max(C.sum(1)/pi)),float(np.max(C.sum(0)/po)));assert horizon>0
    # Rescale stock capacity by common positive factor; use physical weights for the output.
    scale=float(P.max());Cn=C/scale;pin=pi/scale;pon=po/scale;rows=[];raw={}
    for steps in [8,16,32]:
      dt=horizon/steps
      vb=a0.copy();jb=0.
      for k in range(steps):
        vb=(pi*vb+dt*C@b0)/(pi+dt*C.sum(1))
        flux=C*(b0[None,:]-vb[:,None]);jb+=dt*np.sum((x[:m,None]-x[None,m:])*flux)*ep
      for lam in [1.,10.,100.,1000.]:
        a,b=a0.copy(),b0.copy();da=np.zeros_like(a0);db=np.zeros_like(b0);F0=Cn*(b0[None,:]-a0[:,None]);p=pon*lam;fac=factor(Cn,pin,p,dt);start=time.monotonic();N0=float(pi@a+lam*po@b);J=0.;bal=0.;par=0.;led=[]
        for k in range(steps):
          da,db=increment_step(pin,p,dt,da,db,F0,fac);u=a0+da;v=b0+db
          if k==0:
            M=np.block([[np.diag(pin+dt*Cn.sum(1)),-dt*Cn],[-dt*Cn.T,np.diag(p+dt*Cn.sum(0))]])
            full=solve(M,np.r_[pin*a,p*b],assume_a='pos');par=float(np.linalg.norm(np.r_[u,v]-full)/np.linalg.norm(full));assert par<1e-10
          assert (u>0).all() and (v>0).all()
          J+=dt*np.sum((x[:m,None]-x[None,m:])*C*((b0[None,:]-a0[:,None])+(db[None,:]-da[:,None])))*ep
          a,b=u,v;N=float(pi@a+lam*po@b);bal=max(bal,abs(pi@da+lam*po@db)/N0,abs(N-N0)/N0);led.append([N,J,float(np.max(abs(db)))])
        direct=float(ep*(x[:m]@(pi*da)+x[m:]@(lam*po*db)));assert abs(J-direct)<1e-9*max(abs(J),abs(direct),1e-25)
        assert bal<1e-12
        rows.append(dict(steps=steps,capacity=lam,horizon_s=horizon,recoil_eV_H=J,bath_eV_H=jb,relative_recoil_difference=abs(J-jb)/abs(jb),inner_relative_L1=float(np.sum(pi*abs(a-vb))/np.sum(pi*abs(vb))),outer_relative_L1=float(np.sum(po*abs(b-b0))/np.sum(po*abs(b0))),number_defect=bal,energy_defect=J-direct,first_step_dense_relative=par,wall_seconds=time.monotonic()-start))
        raw[f's{steps}_l{int(lam)}_ledger']=np.array(led);raw[f's{steps}_l{int(lam)}_a']=a;raw[f's{steps}_l{int(lam)}_b']=b;raw[f's{steps}_l{int(lam)}_da']=da;raw[f's{steps}_l{int(lam)}_db']=db
    np.savez_compressed(D/'RESERVOIR.npz',**raw)
    (D/'RESERVOIR.json').write_text(json.dumps(dict(scope='frozen reciprocal cross-only graph actual first knot; lambda scales exterior capacity at fixed initial activity; no live owner feedback',input_sha=hashlib.sha256((D/'KNOT_1.npz').read_bytes()).hexdigest(),rows=rows,raw_sha=hashlib.sha256((D/'RESERVOIR.npz').read_bytes()).hexdigest()),indent=2)+'\n')
    print('RESERVOIR',[(r['steps'],r['capacity'],r['relative_recoil_difference']) for r in rows],flush=True)
if __name__=='__main__':main()
