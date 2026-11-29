"""Multi-edge affine completion, actual source temperature/ratio range and exact variance budget."""
from pathlib import Path
import sys,json,hashlib,time
import numpy as np
from scipy.optimize import linprog
D=Path(__file__).resolve().parent;V=D.parent/'r118c4v_finite_pair';sys.path.insert(0,str(V));from cold import Graph,context,nd
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(a,b):return float(np.linalg.norm(a-b)/max(np.linalg.norm(b),1e-300))
def main():
 c=context(128);G=Graph(c);e=G.e;M1=G.M[1];Mi=np.rint(np.linalg.inv(M1)).astype(np.longdouble);assert np.array_equal(M1@Mi,np.eye(80));edge1=G.edges[1];nears=len(edge1);ids=G.ids;ld=np.longdouble;rows=[];arr={}
 def repair(T):
  pi=np.exp(-(e-e[40])/(T*nd.K_B_EV_K));pi[40]*=3;pi/=pi.sum();b=pi[ids]*(nd.E21_EV**2*2*T*nd.K_B_EV_K/nd.M_H_EV_C2)*G.tab[100:180,1];bb=b.astype(ld);g0=Mi@bb;sc0=np.array([min(bb[M1[:,k]>0]) for k in range(nears)],dtype=ld);neg=int(np.sum(g0<0));margin=float(np.min(g0/sc0));attempt=[];out=None
  for width in [1,2,3,4,6]:
   edges=np.array([(i,j) for i in range(81) for j in range(i+1,min(81,i+width+1))]);M=np.zeros((81,len(edges)));M[edges[:,0],np.arange(len(edges))]=1;M[edges[:,1],np.arange(len(edges))]=1;M=M[ids];near=edges[:,1]-edges[:,0]==1;lon=~near;U=Mi@M[:,lon].astype(ld);g=np.zeros(len(edges),dtype=ld);floor=min(1e-6,max(1e-9,-.1*margin)) if neg else 0.
   if width==1:
    if np.any(g0<0):attempt.append(dict(width=1,status='negative'));continue
    g[near]=g0
   else:
    sc=np.array([min(bb[M[:,k]>0]) for k in np.flatnonzero(lon)],dtype=ld);A=U*sc[None,:]/sc0[:,None];rhs=g0/sc0-floor
    r=linprog(np.array(sc/b.sum(),float),A_ub=np.array(A,float),b_ub=np.array(rhs,float),bounds=(0,None),method='highs',options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9})
    if not r.success:attempt.append(dict(width=width,status=int(r.status),message=r.message));continue
    t=np.array(r.x,dtype=ld)*sc;g[lon]=t;g[near]=g0-U@t
   budget=float(np.max(abs(M.astype(ld)@g/bb-1)));minrel=float(np.min(g[near]/sc0))
   if np.min(g)<0 or budget>1e-11:attempt.append(dict(width=width,status='numerical',budget=budget,minrel=minrel));continue
   i,j=edges.T;de=e[j]-e[i];co=np.asarray(g/de**2,float);Q=np.zeros((81,81));Q[j,i]=co/pi[i];Q[i,j]=co/pi[j];np.fill_diagonal(Q,-Q.sum(0));db=Q*pi[None,:];balance=rel(db,db.T);eq=float(np.max(abs(Q@pi))/(np.max(abs(Q))*pi.max()));assert balance<1e-12 and eq<1e-12
   fourth=np.asarray(M.astype(ld)@(g*de**2)/bb,float)
   out=dict(T=float(T),negative_nearest=neg,width=width,active_long=int(np.count_nonzero(g[lon]>0)),budget=budget,min_nearest_relative=minrel,long_fraction=float(g[lon].sum()/g.sum()),balance=balance,equilibrium=eq,attempts=attempt,fourth_max=float(fourth.max()),fourth_min=float(fourth.min()));return out,Q
  return dict(T=float(T),negative_nearest=neg,width=None,attempts=attempt),None
 ref=D.parent/'r118c4h_goal_adjoint/goal_q3_128_-0.5.npz';he=np.load(ref)['he'];ts=[(i,c.model.tcmb0_K*np.exp(-he[i])) for i in [1,99,512,918,974,1773]]
 st=time.monotonic()
 for i,tr in ts:
  for ratio in [.1,.15,.2,.3,.4,.5,1.]:
   row,Q=repair(tr*ratio);row.update(step=i,ratio=ratio);rows.append(row)
   if Q is not None:arr[f'{i}_{ratio:g}']=Q
   print(json.dumps(row),flush=True)
 np.savez_compressed(D/'MULTI.npz',**arr);(D/'MULTI.json').write_text(json.dumps(dict(rows=rows,source_sha=sha(ref),seconds=time.monotonic()-st,scope='actual source energy/rate table and Tr snapshots, imposed ratio sweep; LP on eliminated long-edge variables, exact integer-nearest completion. Not physical cold evolution or proof for all T.'),indent=2,allow_nan=False)+'\n')
if __name__=='__main__':main()
