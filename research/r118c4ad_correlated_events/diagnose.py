"""Positive omitted support and native event-action scale, no subtractive loss fraction."""
from pathlib import Path
import numpy as np,json,hashlib
D=Path(__file__).resolve().parent;Y=D.parent/'r118c4ab_owner_decomposition'
B=Path.home()/'worktrees/bass-r109-native-20261124/research/r118c4ab_chart_coupling/native_snapshot/INTEGRATED.npz'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 j=json.loads((D/'EVENTS.json').read_text());z=np.load(D/'EVENTS.npz');a=np.load(B);Q=np.load(Y/'OWNERS.npz')['Q'];rows=[]
 for n in [1,4,8]:
  x=(a['bounds'][:,0,None]+np.diff(a['bounds'],axis=1)*np.arange(n+1)/n).ravel();N=len(x);K=np.zeros((N,N))
  for (i,jj),v in zip(a['pairs'],a[f'Q{n}']):
   ii=slice(i*(n+1),(i+1)*(n+1));kk=slice(jj*(n+1),(jj+1)*(n+1));K[ii,kk]+=v
   if i!=jj:K[kk,ii]+=v.T
  K=(K+K.T)/2
  for s in ['wing','centre','full']:
   tag=f'{n}_{s}_quantile_departure';idx=z[tag+'_idx'];xx=z[tag+'_coords'];v=z[tag+'_v'];F=z[tag+'_F'];mask=np.zeros((N,N),bool)
   groups=[np.arange(4),np.arange(4,8)] if s=='wing' else [np.arange(len(xx))];q=np.zeros_like(Q)
   for group in groups:
    jj=idx[group];q[np.ix_(jj,jj)]=Q[np.ix_(jj,jj)];ids=np.flatnonzero((x>=xx[group][0])&(x<=xx[group][-1]));mask[np.ix_(ids,ids)]=True
   np.fill_diagonal(q,0);np.fill_diagonal(q,-q.sum(0));native=(q@v)[idx];m=float(K[~mask].sum()/K.sum())
   row=dict(n=n,support=s,omitted_positive_fraction=m,com_to_native_action_L1=float(np.sum(abs(F))/np.sum(abs(native))),native_gross=float(np.sum(abs(native))),com_gross=float(np.sum(abs(F))),coherence_loss_ratio=float(np.linalg.norm(F-native)/np.linalg.norm(native)))
   rows.append(row);print(row,flush=True)
 (D/'DIAGNOSE.json').write_text(json.dumps(dict(rows=rows,kernel_sha=sha(B),events_sha=sha(D/'EVENTS.npz'),scope='actual represented event support and native signed action comparison at candidate state'),indent=2)+'\n')
if __name__=='__main__':main()
