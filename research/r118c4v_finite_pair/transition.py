"""Check exact affine width2 repair at the C4U native admissibility boundary."""
from pathlib import Path
import numpy as np,json,hashlib
from cold import Graph,context,nd
D=Path(__file__).resolve().parent;P=D.parent;U=P/'r118c4u_paired_atomic'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(a,b):return float(np.linalg.norm(a-b)/max(np.linalg.norm(b),1e-300))
def main():
 c=context(128);G=Graph(c);r=json.loads((U/'TRANSITION.json').read_text());T=r['transitions'][0]['T_K'];e=G.e;edge=G.edges[2];M=G.M[2];i,j=edge.T;de=e[j]-e[i]
 def moments(T,Q):
  pi=np.exp(-(e-e[40])/(T*nd.K_B_EV_K));pi[40]*=3;pi/=pi.sum();b=pi[G.ids]*(nd.E21_EV**2*2*T*nd.K_B_EV_K/nd.M_H_EV_C2)*G.tab[100:180,1];g=Q[j,i]*pi[i]*de**2;return e@Q,(M@(g*de**2))/b,g
 ref,s=G.graph(T*(1+1e-10),'wide');dr,fo,_=moments(T*(1+1e-10),ref);rows=[];a={'reference':ref}
 for eps in [1e-3,1e-5,1e-7,1e-9,1e-10]:
  t=T*(1-eps);Q,stat=G.graph(t,'wide');d,f,g=moments(t,Q);row=dict(eps=eps,T=t,branch=stat['branch'],budget=stat['budget'],long_fraction=stat['long_fraction'],active_long_edges=stat['active_long_edges'],generator_gap=rel(Q,ref),drift_gap=rel(d,dr),fourth_gap=rel(f,fo));assert row['budget']<1e-10;rows.append(row);a[f'{eps:g}']=Q;print(json.dumps(row),flush=True)
 old=np.load(U/'cold_wide.npz');new=np.load(D/'cold_wide.npz');gap=np.max(abs(new['y']-old['y']),axis=0)
 out=dict(rows=rows,threshold=T,history_max_state_gap=gap.tolist(),history_last_relative=rel(new['last'],old['last']),prior_sha=sha(U/'TRANSITION.json'),new_history_sha=sha(D/'cold_wide.npz'),scope='actual graph owner with exact affine completion and adaptive floor; local finite boundary checks, controlled cold bath only')
 np.savez_compressed(D/'TRANSITION.npz',**a);(D/'TRANSITION.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n')
if __name__=='__main__':main()
