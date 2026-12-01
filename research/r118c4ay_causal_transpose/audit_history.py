"""Independent dense replay of stored causal factors; explicit reverse not reused."""
from pathlib import Path
import numpy as np,json,hashlib,math
from scipy.linalg import solve
D=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(a,b):return float(np.linalg.norm(a-b)/max(np.linalg.norm(a),np.linalg.norm(b),1e-300))
def main():
 j=json.loads((D/'HISTORY.json').read_text());assert j['raw_sha']==sha(D/'HISTORY.npz')
 z=dict(np.load(D/'HISTORY.npz'));K,nr,nin=65,32,313;nout=314;assert z['Aoo'].shape==(K,304,304) and z['br'].shape==(K,nr,nin) and z['E'].shape==(K,nout,nin)
 oo=z['oo'];I=z['I'];src=z['source_indices'];ridx=z['ridx'];ray=np.arange(nr)[:,None];rows=[]
 for mode in ['hold','linear']:
  ids=z[mode+'_indices'];w=z[mode+'_weights'];bi=z[mode+'_blue_indices'];bw=z[mode+'_blue_weights']
  assert ids.shape==w.shape==(K,nr,nin,2) and (w>=0).all()
  assert np.allclose(w.sum(-1),(z['retarded_clock']>=z['clock'][0]).astype(float))
  for i in range(K):assert np.all(ids[i][w[i]>0]<i)
  for label in ['smooth','impulse']:
   O=np.zeros((K,nr,nout));blue=[]
   for i in range(K):
    # Original data path only; dense solve independently from sparse LU implementation.
    J=np.zeros((nr,nin))
    for m in range(2):J+=w[i,...,m]*O[ids[i,...,m],ray,src[None,:]]
    rr=np.bincount(ridx,weights=np.sum(z['br'][i]*J,axis=0),minlength=nin)
    p=z['Zf'][i]@z[label][i];p[oo]+=solve(z['Aoo'][i]/z['sc'][i,:,None],rr[oo]/z['sc'][i],check_finite=False)
    e=z['E'][i]@p
    O[i,:,:311]=z['tr'][i]*e[None,:311]+z['direct'][i]*J[:,:311];O[i,:,311:]=e[311:];O[i][:,I]=z[label][i,None,:8]
    val=0.
    for m in range(2):val+=float(z['blue_weights'][i]@(bw[i,:,0,m]*O[bi[i,:,0,m],np.arange(nr),z['blue_indices'][i]]))
    blue.append(val)
   e0=rel(O,z[mode+'_'+label+'_out']);e1=rel(np.asarray(blue),z[mode+'_'+label+'_blue']);assert max(e0,e1)<1e-10,(mode,label,e0,e1)
   if label=='smooth':
    lhs=float(np.sum(O*z[mode+'_q'])+np.asarray(blue)@z[mode+'_bq']);rhs=float(np.sum(z[label]*z[mode+'_fbar']))
   else:
    lhs=float(np.linspace(.1,1.,K)@np.asarray(blue));rhs=float(np.sum(z[label]*z[mode+'_blue_impulse_fbar']))
   d=abs(lhs-rhs)/max(abs(lhs),abs(rhs),1.);assert d<1e-10
   rows.append(dict(mode=mode,direction=label,dense_out_rel=e0,dense_blue_rel=e1,independent_dot_relative=d))
 out=dict(scope='Dense independent forward replay of every actual stored local factor and strict causal gather; dot check against archived transpose; same endpoint approximation',rows=rows,history_sha=j['raw_sha'])
 (D/'AUDIT.json').write_text(json.dumps(out,indent=2)+'\n');print(out,flush=True)
if __name__=='__main__':main()
