"""Frozen early-window source schedules on disjoint late native spectra; conditional cross-only bath."""
from pathlib import Path
import numpy as np,json,math,hashlib,time,sys
from scipy.constants import h,k,c,e
D=Path(__file__).resolve().parent;P=D.parent/'r118c4ao_event_nodes'
sys.path.insert(0,str(D.parent/'r118c4ar_driven_reduction'));from driven import clock

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,v):Path(p).write_text(json.dumps(v,indent=2,allow_nan=False)+'\n')
def map_fractions(ts,fractions):
    ts=np.asarray(ts);fractions=np.asarray(fractions);n=len(ts);count=len(fractions)
    assert 2<=count<=n and fractions[0]==0 and fractions[-1]==1 and np.all(np.diff(fractions)>0) and np.all(np.diff(ts)>0)
    ids=[0]
    for j,f in enumerate(fractions[1:-1],start=1):
        nearest=int(np.argmin(abs(ts-(ts[0]+f*(ts[-1]-ts[0])))))
        ids.append(int(np.clip(nearest,ids[-1]+1,n-count+j)))
    ids.append(n-1);out=np.array(ids);assert len(out)==count and np.all(np.diff(out)>0)
    return out

def optimal(cost,count):
    n=len(cost);values=np.full((count,n),np.inf);pre=np.full((count,n),-1,int);values[0,0]=0.
    for j in range(1,count):
        for b in range(j,n):
            a=np.arange(j-1,b);v=values[j-1,a]+cost[a,b];winner=np.argmin(v);values[j,b]=v[winner];pre[j,b]=a[winner]
    ids=[n-1]
    for j in range(count-1,0,-1):ids.append(int(pre[j,ids[-1]]))
    return np.array(ids[::-1]),float(values[-1,-1])

def main():
    start=time.monotonic();frozen=json.loads((D/'FROZEN_TRAINING.json').read_text());freeze_sha=sha(D/'FROZEN_TRAINING.json')
    capmeta=json.loads((D/'CAPTURE.json').read_text());assert capmeta['frozen_training_sha']==freeze_sha
    g=np.load(P/'GRAPH_fine.npz');cap=np.load(D/'CAPTURE.npz');m=int(g['inner_count']);xx=g['x'];x,y=xx[:m],xx[m:];w=g['wx'];scale=float(g['scale']);ep=float(g['energy_offset_eV']);d0=ep*e/h
    u,xi,T,H,nh,Tr=cap['clock'].T;ts=clock(u,H);dt=np.r_[0,np.diff(ts)];eta=1-xi;n=len(ts);assert n==128
    metas=[json.loads((D/f'KNOT_{i}.json').read_text()) for i in [1,64,128]];kn=[dict(np.load(D/f'KNOT_{i}.npz')) for i in [1,64,128]]
    for j,idx in enumerate([1,64,128]):
        assert metas[j]['raw_sha']==sha(D/f'KNOT_{idx}.npz') and metas[j]['capture_sha']==sha(D/'CAPTURE.npz') and np.array_equal(kn[j]['x'],xx)
    nu=kn[0]['nu'];ns=cap['nu'];o=np.argsort(ns);ns=ns[o];occ=cap['occupation'][:,o]
    activity=np.array([np.interp(nu,ns,a*np.exp(h*ns/(k*t))) for a,t in zip(occ,T)]);a=activity[:,m:]
    Pi=np.array([8*np.pi*d0/c**3*nu*nu*np.exp(-h*nu/(k*t))*w/nn for t,nn in zip(T,nh)])
    assert np.all(activity>0) and np.all(Pi>0) and ns.min()<nu.min()<nu.max()<ns.max()
    normalized=[q['C']/eta[j] for q,j in zip(kn,[0,63,127])]
    def mat(i):
        j=0 if i<=63 else 1;l,r=[0,63] if j==0 else [63,127];f=(T[i]-T[l])/(T[r]-T[l]);assert -1e-12<=f<=1+1e-12
        return eta[i]*((1-f)*normalized[j]+f*normalized[j+1])
    matrices=np.array([mat(i) for i in range(n)]);dx=x[:,None]-y[None,:]
    loss=matrices.sum(2)/Pi[:,:m];K=np.sum(matrices*dx,axis=2)/Pi[:,:m];qrow=np.sum(matrices*dx,axis=1);inv=1/(1+dt[:,None]*loss);n0=Pi[0,:m]*activity[0,:m]/scale
    def coefficients(C,ii):return [C.sum(1)/Pi[ii,:m],C@a[ii]/scale,np.sum(dx*C,axis=1)/Pi[ii,:m],float(np.sum(dx*C*a[ii])/scale)]
    f=(T[63]-T[0])/(T[-1]-T[0]);approx=eta[63]*((1-f)*normalized[0]+f*normalized[2]);direct=coefficients(kn[1]['C'],63);test=coefficients(approx,63)
    kernel_gap=[float(np.linalg.norm(v-z)/max(np.linalg.norm(z),1e-300)) for v,z in zip(test,direct)]
    def run(A):
        v=n0.copy();E=bn=bu=0.;ls=[]
        for i in range(1,n):
            b=matrices[i]@A[i]/scale;q=qrow[i]@A[i]/scale;z=(v+dt[i]*b)*inv[i];assert np.all(z>0)
            f=z-v;Q=dt[i]*(q-K[i]@z);E+=Q;bn-=f.sum();bu+=Q-x@f;v=z;ls.append([v.sum(),x@v,bn,bu,E,v.min()])
        ls=np.array(ls);nd=float(np.max(abs(ls[:,0]+ls[:,2]-n0.sum())));ed=float(np.max(abs(ls[:,1]+ls[:,3]-x@n0-ls[:,4])))
        assert nd<1e-12 and ed<1e-11,(nd,ed)
        return v,ls,nd,ed
    ref,ledger,nd,ed=run(a);J=ledger[-1,4];lam=np.zeros_like(loss)
    for i in range(n-1,0,-1):lam[i]=-dt[i]*K[i]+(inv[i+1]*lam[i+1] if i<n-1 else 0.)
    omega=np.zeros_like(a)
    for i in range(1,n):omega[i]=dt[i]*(qrow[i]+(inv[i]*lam[i])@matrices[i])/scale
    # Late oracle deliberately sees all late spectra. Its paths cannot overwrite frozen training.
    cost=np.zeros((n,n))
    for l in range(n-1):
        for r in range(l+1,n):
            js=np.arange(l+1,r);f=(ts[js]-ts[l])/(ts[r]-ts[l]);error=(1-f[:,None])*a[l]+f[:,None]*a[r]-a[js]
            cost[l,r]=np.sum(abs(np.sum(omega[js]*error,axis=1)))
    rows=[];raw=dict(time_s=ts,activity=activity,Pi=Pi,N0=n0,full=ref,full_ledger=ledger,omega=omega,goal_cost=cost,loss_coeff=loss,energy_loss=K)
    for count in [5,9,17,33]:
        tr=frozen['schedules'][str(count)];oracle,objective=optimal(cost,count)
        policies={'uniform_index':np.rint(np.linspace(0,n-1,count)).astype(int),'transferred_goal_index':np.array(tr['indices']),'transferred_goal_time':map_fractions(ts,tr['time_fraction']),'late_offline_oracle':oracle}
        for label,ids in policies.items():
            assert len(ids)==count and ids[0]==0 and ids[-1]==n-1 and np.all(np.diff(ids)>0)
            A=np.array([np.interp(ts,ts[ids],a[ids,j]) for j in range(a.shape[1])]).T;assert np.all(A>0)
            v,ls,nerr,eerr=run(A);delta=float(ls[-1,4]-J);contributions=np.sum(omega*(A-a),axis=1);pred=math.fsum(contributions);adjdef=abs(delta-pred)*ep*scale;assert adjdef<1e-18,(label,count,adjdef)
            envelope=float(np.sum(abs(contributions)));assert abs(pred)<=envelope*(1+1e-12)
            row=dict(count=count,lane=label,indices=ids.tolist(),prospective=label!='late_offline_oracle',oracle_objective=objective if label=='late_offline_oracle' else None,recoil_eV_H=float(ls[-1,4]*ep*scale),signed_error_eV_H=float(delta*ep*scale),relative_recoil_error=float(abs(delta)/abs(J)),adjoint_error_eV_H=float(pred*ep*scale),adjoint_defect_eV_H=adjdef,finite_goal_envelope_eV_H=float(envelope*ep*scale),activity_relative=float(np.linalg.norm(A-a)/np.linalg.norm(a)),stock_L1_scaled=float(abs(v-ref).sum()),stock_L1_photons_H=float(abs(v-ref).sum()*scale),number_defect=nerr,energy_defect=eerr)
            rows.append(row);tag=f'{label}_{count}';raw[tag+'_ids']=ids;raw[tag+'_ledger']=ls;raw[tag+'_final']=v
            print('HOLDOUT',count,label,row['relative_recoil_error'],flush=True)
    np.savez_compressed(D/'HOLDOUT.npz',**raw);assert sha(D/'FROZEN_TRAINING.json')==freeze_sha
    write(D/'RESULT.json',dict(scope='disjoint late128 endpoint source compression on same prescribed physical clock, positive diagonal cross-only bath with3 direct temperature kernel knots; initial stock fixed across all lanes',training=[1,128],test=[897,1024],reference_recoil_eV_H=float(J*ep*scale),duration_s=float(ts[-1]),kernel_midpoint_relative=kernel_gap,reference_number_defect=nd,reference_energy_defect=ed,rows=rows,capture_sha=sha(D/'CAPTURE.npz'),frozen_training_sha=freeze_sha,raw_sha=sha(D/'HOLDOUT.npz'),kernel_inputs=metas,seconds=time.monotonic()-start))
if __name__=='__main__':main()
