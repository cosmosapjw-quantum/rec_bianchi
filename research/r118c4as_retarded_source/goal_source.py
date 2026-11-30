"""Exact discrete source-only adjoint for diagonal BE; offline sample compression on same actual prefix."""
from pathlib import Path
import numpy as np,json,math,hashlib,time
D=Path(__file__).resolve().parent;P=D.parent/'r118c4ao_event_nodes'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dp(cost,count):
 n=len(cost);v=np.full((count,n),np.inf);pre=np.full((count,n),-1,int);v[0,0]=0.
 for j in range(1,count):
  for b in range(j,n):
   a=np.arange(j-1,b);z=v[j-1,a]+cost[a,b];k=np.argmin(z);v[j,b]=z[k];pre[j,b]=a[k]
 ids=[n-1]
 for j in range(count-1,0,-1):ids.append(int(pre[j,ids[-1]]))
 return np.array(ids[::-1]),float(v[-1,-1])
def main():
 g=np.load(P/'GRAPH_fine.npz');z=np.load(D/'CAPTURE.npz');r=np.load(D/'HISTORY.npz');m=int(g['inner_count']);x=g['x'][:m];y=g['x'][m:];ep=float(g['energy_offset_eV']);scale=float(g['scale']);ts=r['time_s'];T=z['clock'][:,2];eta=1-z['clock'][:,1];a=r['activity'][:,m:];Pi=r['Pi'];n0=r['N0'];loss=r['loss_coeff'];K=r['energy_loss'];dt=np.r_[0,np.diff(ts)]
 C=[np.load(D/f'KNOT_{i}.npz')['C']/eta[i-1] for i in [1,64,128]]
 def mat(i):
  j=0 if i<64 else 1;l,u=[0,63] if j==0 else [63,127];f=(T[i]-T[l])/(T[u]-T[l]);return eta[i]*((1-f)*C[j]+f*C[j+1])
 inv=1/(1+dt[:,None]*loss);lam=np.zeros_like(loss)
 for i in range(127,0,-1):lam[i]=-dt[i]*K[i]+(inv[i+1]*lam[i+1] if i<127 else 0.)
 omega=np.zeros_like(a);dx=x[:,None]-y[None,:]
 for i in range(1,128):
  M=mat(i);omega[i]=dt[i]*(np.sum(dx*M,axis=0)+(inv[i]*lam[i])@M)/scale
 # Exact source-only derivative verification with an independent small perturbation.
 def calc(A):
  n=n0.copy();J=0.
  for i in range(1,128):
   M=mat(i);b=M@A[i]/scale;q=np.sum(dx*M*A[i][None,:])/scale;n=(n+dt[i]*b)*inv[i];J+=dt[i]*(q-K[i]@n)
  return n,J
 nf,J=calc(a);assert np.max(abs(nf-r['full']))<1e-12
 test=a.copy();test[31:47]*=1.0001;_,j=calc(test);pred=math.fsum(np.sum(omega*(test-a),axis=1));assert abs((j-J)-pred)*ep*scale<1e-18
 n=len(ts);cost=np.zeros((n,n));stockcost=np.zeros((n,n))
 for l in range(n-1):
  for u in range(l+1,n):
   ids=np.arange(l+1,u);f=(ts[ids]-ts[l])/(ts[u]-ts[l]);err=(1-f[:,None])*a[l]+f[:,None]*a[u]-a[ids]
   cost[l,u]=np.sum(abs(np.sum(omega[ids]*err,axis=1)))
   stockcost[l,u]=np.sum(np.linalg.norm(err,axis=1))
 rows=[]
 for count in [5,9,17,33]:
  for label in ['uniform','activity_dp','goal_dp']:
   if label=='uniform':ids=np.unique(np.rint(np.linspace(0,127,count)).astype(int));objective=None
   else:ids,objective=dp(cost if label=='goal_dp' else stockcost,count)
   AA=np.array([np.interp(ts,ts[ids],a[ids,k]) for k in range(a.shape[1])]).T;nn,j=calc(AA);p=math.fsum(np.sum(omega*(AA-a),axis=1));assert abs(j-J-p)*ep*scale<1e-18
   rows.append(dict(count=count,lane=label,indices=ids.tolist(),objective=objective,recoil_eV_H=float(j*ep*scale),signed_error_eV_H=float((j-J)*ep*scale),relative_error=float(abs(j-J)/abs(J)),adjoint_error_eV_H=float(p*ep*scale),gross_source_goal=float(np.sum(abs(np.sum(omega*(AA-a),axis=1)))*ep*scale),activity_relative=float(np.linalg.norm(AA-a)/np.linalg.norm(a)),stock_L1=float(abs(nn-nf).sum())))
 np.savez_compressed(D/'GOAL_SOURCE.npz',omega=omega,goal_cost=cost,activity_cost=stockcost)
 (D/'GOAL_SOURCE.json').write_text(json.dumps(dict(scope='offline same-history fixed sample budget optimization using exact linear diagonal BE source-only adjoint; no future prediction or global source estimate; all 128 actual spectra used in training',history_sha=sha(D/'HISTORY.npz'),raw_sha=sha(D/'GOAL_SOURCE.npz'),perturbation_defect_eV_H=float((j-J-p)*ep*scale),reference_eV_H=float(J*ep*scale),rows=rows),indent=2)+'\n')
 print([(r['count'],r['lane'],r['relative_error'],r['activity_relative']) for r in rows],flush=True)
if __name__=='__main__':main()
