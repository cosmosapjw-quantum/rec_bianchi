"""Separate time-discretization and temperature-kernel interpolation from fixed-grid source sampling."""
from pathlib import Path
import numpy as np,json,time,hashlib
from scipy.constants import h,k,c,e
D=Path(__file__).resolve().parent;P=D.parent/'r118c4ao_event_nodes'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    q=np.load(D/'HOLDOUT.npz');g=np.load(P/'GRAPH_fine.npz');cap=np.load(D/'CAPTURE.npz');xx=g['x'];m=int(g['inner_count']);x,y=xx[:m],xx[m:];dx=x[:,None]-y[None,:];ep=float(g['energy_offset_eV']);scale=float(g['scale']);d0=ep*e/h;w=g['wx'];ts=q['time_s'];a=q['activity'];n0=q['N0'];T=cap['clock'][:,2];eta=1-cap['clock'][:,1];nh=cap['clock'][:,4]
    idx=[0,63,127];kn=[np.load(D/f'KNOT_{j+1}.npz') for j in idx];norm=[v['C']/eta[j] for v,j in zip(kn,idx)];nu=kn[0]['nu'];out={};rows=[]
    def kernel(temp,neutral,ids):
        bounds=T[ids];ii=int(np.clip(np.searchsorted(-bounds,-temp,side='right')-1,0,len(ids)-2));l,r=ids[ii:ii+2];f=(temp-T[l])/(T[r]-T[l]);lookup={0:norm[0],63:norm[1],127:norm[2]};return neutral*((1-f)*lookup[l]+f*lookup[r])
    for ids,substeps in [([0,63,127],1),([0,63,127],2),([0,63,127],4),([0,127],1)]:
        start=time.monotonic();v=n0.copy();E=bn=bu=0.;ledger=[]
        for i in range(1,128):
            dt=(ts[i]-ts[i-1])/substeps
            for s in range(1,substeps+1):
                f=s/substeps;temp=(1-f)*T[i-1]+f*T[i];nn=(1-f)*nh[i-1]+f*nh[i];neutral=(1-f)*eta[i-1]+f*eta[i];act=(1-f)*a[i-1,m:]+f*a[i,m:]
                C=kernel(temp,neutral,ids);pi=8*np.pi*d0/c**3*nu[:m]**2*np.exp(-h*nu[:m]/(k*temp))*w[:m]/nn;loss=C.sum(1)/pi;K=np.sum(dx*C,axis=1)/pi;b=C@act/scale;es=np.sum(dx*C*act)/scale
                z=(v+dt*b)/(1+dt*loss);assert np.all(z>0);dv=z-v;dE=dt*(es-K@z);E+=dE;bn-=dv.sum();bu+=dE-x@dv;v=z;ledger.append([v.sum(),x@v,bn,bu,E,v.min()])
        ledger=np.array(ledger);nd=np.max(abs(ledger[:,0]+ledger[:,2]-n0.sum()));ed=np.max(abs(ledger[:,1]+ledger[:,3]-x@n0-ledger[:,4]));assert nd<1e-12 and ed<1e-11
        label=f'kernel{len(ids)}_sub{substeps}';out[label+'_ledger']=ledger;out[label+'_final']=v
        row=dict(lane=label,kernel_knots=len(ids),substeps=substeps,steps=len(ledger),recoil_eV_H=float(E*ep*scale),number_defect=float(nd),energy_defect=float(ed),wall_seconds=time.monotonic()-start);rows.append(row);print('BUDGET',row,flush=True)
    baseline=json.loads((D/'RESULT.json').read_text())['reference_recoil_eV_H'];assert abs(rows[0]['recoil_eV_H']-baseline)<1e-18
    for r in rows:r['difference_from_discrete_base_eV_H']=r['recoil_eV_H']-baseline;r['relative_to_discrete_base']=abs(r['recoil_eV_H']-baseline)/abs(baseline)
    d12=abs(rows[0]['recoil_eV_H']-rows[1]['recoil_eV_H']);d24=abs(rows[1]['recoil_eV_H']-rows[2]['recoil_eV_H']);order=float(np.log2(d12/d24)) if d12>0 and d24>0 else None
    np.savez_compressed(D/'BUDGET.npz',**out)
    result=dict(scope='conditional full dense-source bath; accepted time intervals subdivided with linear physical T,nH,neutral fraction and activity controls; not a new native coupled history;2/3-knot kernel and1/2/4-step refinements remain distinct error estimates',rows=rows,observed_time_order=order,baseline_sha=sha(D/'RESULT.json'),raw_sha=sha(D/'BUDGET.npz'))
    (D/'BUDGET.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
