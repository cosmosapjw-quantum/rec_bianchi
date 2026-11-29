"""Width-two active-set transition audit on the dynamically cooled actual history."""
from pathlib import Path
import numpy as np,json,hashlib
from scipy.optimize import brentq,linprog
from cold import Graph,context,nd
D=Path(__file__).resolve().parent;P=D.parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def norm(x):return float(np.linalg.norm(x))
def rel(x,y):return norm(x-y)/max(norm(y),1e-300)
def main():
 c=context(128);G=Graph(c);M=G.M[1];edge=G.edges[1];i,j=edge.T;M2=G.M[2];ed2=G.edges[2];nn=ed2[:,1]-ed2[:,0]==1;de=ed2[:,1]-ed2[:,0];Mi=np.linalg.inv(M);assert np.array_equal(M@np.rint(Mi),np.eye(80));Mi=np.rint(Mi)
 def budgets(T):
  pi=np.exp(-(G.e-G.e[40])/(T*nd.K_B_EV_K));pi[40]*=3;pi/=pi.sum();b=pi[G.ids]*(nd.E21_EV**2*2*T*nd.K_B_EV_K/nd.M_H_EV_C2)*G.tab[100:180,1];scale=np.array([min(b[M[:,k]>0]) for k in range(80)]);g=Mi@b;return pi,b,g,scale
 def f(T):
  _,b,g,sc=budgets(T);return float(np.min(g/sc))
 hist=np.load(D/'cold_wide.npz');Ts=hist['y'][:,1]*3000;branches=[]
 for k,T in enumerate(Ts):
  Q,s=G.graph(float(T),'wide');branches.append(s['branch'])
 roots=[]
 for k in range(1,len(Ts)):
  if f(Ts[k-1])*f(Ts[k])<0:roots.append((k,brentq(f,min(Ts[k-1:k+1]),max(Ts[k-1:k+1]),xtol=1e-10)))
 assert roots, 'no crossing'
 def candidate(T,adaptive):
  pi,b,g0,sc0=budgets(T);m=float(np.min(g0/sc0))
  if m>=0:
   ed=edge;g=g0;MM=M;floor=0.
  else:
   ed=ed2;MM=M2;sc=np.array([min(b[MM[:,k]>0]) for k in range(len(ed))]);A=MM*sc[None,:]/b[:,None];floor=min(1e-6,-.1*m) if adaptive else 1e-6;low=np.where(nn,floor,0.);cost=np.where(nn,0.,1.)*sc/b.sum()
   r=linprog(cost,A_eq=A,b_eq=np.ones(80),bounds=list(zip(low,np.full(len(ed),np.inf))),method='highs',options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9});assert r.success,(T,r.message);g=r.x*sc
  a,b0=ed.T;dx=G.e[b0]-G.e[a];co=g/dx**2;Q=np.zeros((81,81));Q[b0,a]=co/pi[a];Q[a,b0]=co/pi[b0];np.fill_diagonal(Q,-Q.sum(0));budget=float(np.max(abs(MM@g/b-1)));drift=G.e@Q;fourth=(MM@(g*dx**2))/b
  assert budget<1e-7 and np.min(g)>=-1e-14*max(g)
  return Q,drift,fourth,dict(T=float(T),margin=m,floor=floor,budget=budget,long_fraction=float(g[ed[:,1]-ed[:,0]>1].sum()/g.sum()))
 rows=[];arr={}
 for k,T in roots:
  ref,dr,fo,_=candidate(T*(1+1e-10),True)
  for eps in [1e-3,1e-5,1e-7,1e-9]:
   for adapt in [False,True]:
    Q,d,q,r=candidate(T*(1-eps),adapt);r.update(step=k,threshold=T,eps=eps,adaptive_floor=adapt,generator_gap=rel(Q,ref),drift_gap=rel(d,dr),fourth_gap=rel(q,fo));rows.append(r);arr[f'{k}_{eps:g}_{adapt}']=Q;print(json.dumps(r),flush=True)
  arr[f'{k}_reference']=ref
 out=dict(accepted_branches=branches,transitions=[dict(step=k,T_K=T) for k,T in roots],rows=rows,source_sha=sha(D/'cold_wide.npz'),scope='actual accepted thermal path and exact variance LP near native admissibility boundary; adaptive floor candidate not integrated in trajectory; finite continuity diagnostics, not universal proof')
 np.savez_compressed(D/'TRANSITION.npz',**arr);(D/'TRANSITION.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n')
if __name__=='__main__':main()
