"""Finite native positivity reconstruction on all ten actual active cells from C4Q."""
from pathlib import Path
import sys,json,hashlib,numpy as np
D=Path(__file__).resolve().parent;Q=D.parent/'r118c4q_full_gas_diffusion';sys.path.insert(0,str(D.parent/'r118c3x_three_moments'));from positive3 import reconstruct
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(a,b):return float(np.linalg.norm(a-b)/max(np.linalg.norm(b),1e-300))
def main():
 rows=[];arr={};src={}
 for step in [918,919,974]:
  f=Q/f'LP_{step}.npz';a=np.load(f);src[f.name]=sha(f);fr=a['fr'];O=a['O'];co=a['co'];d=a['do'];dc=a['dc'];base,keys,minp=reconstruct(O,fr);assert rel(base,co)<1e-12
  for sg in [0,1]:
   for ep in [2e-5,1e-5,1e-6,1e-4]:
    p=O+ep*d[sg]
    try:z,ls,mi=reconstruct(p,fr)
    except Exception as e:rows.append(dict(step=step,direction=sg,eps=ep,status='rejected',error=str(e)));continue
    # High coefficients are the only nonlinear part; lower coefficients exact linear map.
    fd=(z-co)/ep;K=np.array(keys);L=np.array(ls);same=bool(K.shape==L.shape and np.array_equal(K[:,:2],L[:,:2]));res=[]
    for i,j,*_ in keys:
     i,j=int(i),int(j);err=rel(fd[i,j,3:],dc[sg,i,j,3:]);res.append(err);arr[f'{step}_{sg}_{ep:g}_{i}_{j}']=np.stack([co[i,j],z[i,j],fd[i,j],dc[sg,i,j]])
    row=dict(step=step,direction=sg,eps=ep,status='ok',same_keys=same,count=len(ls),min_positive=mi,high_max_relative=max(res),high_abs_norm=float(np.linalg.norm((fd-dc[sg])[...,3:])),full_relative=rel(fd,dc[sg]));rows.append(row);print(json.dumps(row),flush=True)
 np.savez_compressed(D/'LIMITER.npz',**arr);(D/'LIMITER.json').write_text(json.dumps(dict(rows=rows,source_hash=src,scope='finite native reconstruction of actual C4Q baseline and two directional outgoing moment inputs at specified eps; not C4W active history coupled finite branch replacement'),indent=2,allow_nan=False)+'\n')
if __name__=='__main__':main()
