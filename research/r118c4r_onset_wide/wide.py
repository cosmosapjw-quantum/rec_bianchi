"""Exact budget reversible wider stencil with minimal nonlocal variance transport."""
from pathlib import Path
import numpy as np,json,hashlib,sys
from scipy.optimize import linprog
from scipy.linalg import eigvalsh
D=Path(__file__).resolve().parent;P=D.parent/'r118c4q_full_gas_diffusion'
sys.path.insert(0,str(D.parents[1]/'src'))
from full_bianchi_hyrec.recoil.original_hyrec_native import K_B_EV_K
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 z=np.load(P/'DIFFUSION.npz');data=json.loads((P/'DIFFUSION.json').read_text());e=z['energy'];ids=np.r_[np.arange(40),np.arange(41,81)];rows=[];arrays={'energy':e}
 for x in data['rows']:
  k=f"{x['step']}_{x['ratio']:g}";b=z[k+'_budget'][:,0];pi=np.exp(-(e-e[40])/(x['T']*K_B_EV_K));pi[40]*=3;pi/=pi.sum()
  for width in [1,2,3,4]:
   edge=np.array([(i,j) for i in range(81) for j in range(i+1,min(81,i+width+1))]);M=np.zeros((81,len(edge)));M[edge[:,0],np.arange(len(edge))]=1;M[edge[:,1],np.arange(len(edge))]=1;M=M[ids]
   # Column scaling keeps each edge at the smaller incident budget.
   scale=np.array([min(b[M[:,j]>0]) for j in range(len(edge))]);A=M*scale[None,:]/b[:,None];cost=(edge[:,1]-edge[:,0]>1)*scale/b.sum()
   # floor on nearest-neighbor edges only, cold and warm controls.
   low=np.where(edge[:,1]-edge[:,0]==1,1e-6,0.);r=linprog(cost,A_eq=A,b_eq=np.ones(80),bounds=list(zip(low,np.full(len(edge),np.inf))),method='highs',options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9})
   row=dict(step=x['step'],ratio=x['ratio'],width=width,feasible=bool(r.success),status=int(r.status),native_accepted=x['native_accepted'])
   if r.success:
    g=r.x*scale;er=float(np.max(abs(M@g/b-1)));assert er<1e-7 and np.min(g)>=-1e-16*b.max()
    i,j=edge.T;c=g/(e[j]-e[i])**2;Q=np.zeros((81,81));Q[j,i]=c/pi[i];Q[i,j]=c/pi[j];np.fill_diagonal(Q,-Q.sum(axis=0));Qn=Q/max(np.max(abs(Q)),1e-300);db=Qn*pi[None,:];sim=Qn*np.sqrt(pi[None,:]/pi[:,None]);lam=eigvalsh((sim+sim.T)/2)
    b4=np.sum((M*g[None,:])*(e[j]-e[i])[None,:]**2,axis=1)
    refg=z[k][:,1];ref4=np.sum((M[:,edge[:,1]-edge[:,0]==1]*refg[None,:])*np.diff(e)[None,:]**2,axis=1)
    # Relative drift moment vs prior NNLS proxy; not a physical redistribution benchmark.
    prev=np.zeros((81,81));v=refg/np.diff(e)**2;ii=np.arange(80);prev[ii+1,ii]=v/pi[ii];prev[ii,ii+1]=v/pi[ii+1];np.fill_diagonal(prev,-prev.sum(axis=0))
    drift=e@Q;drift0=e@prev
    row.update(max_relative_budget=er,long_edge_budget_fraction=float(np.sum(g[edge[:,1]-edge[:,0]>1])/np.sum(g)),connected=bool(np.all(g[edge[:,1]-edge[:,0]==1]>0)),gap=float(-lam[-2]),number=float(np.max(abs(Qn.sum(0)))),equilibrium=float(np.max(abs(Qn@pi))/pi.max()),balance=float(np.linalg.norm(db-db.T)/np.linalg.norm(db)),fourth_relative=float(np.linalg.norm(b4-ref4)/np.linalg.norm(ref4)),drift_relative=float(np.linalg.norm(drift-drift0)/max(np.linalg.norm(drift0),1e-300)),native_proxy_relative=float(np.linalg.norm(Q-prev)/np.linalg.norm(prev)))
    assert row['number']<1e-12 and row['equilibrium']<1e-12 and row['balance']<1e-12 and row['connected']
    arrays[k+f'_w{width}']=np.c_[edge,g]
   rows.append(row)
 np.savez_compressed(D/'WIDE.npz',**arrays)
 (D/'WIDE.json').write_text(json.dumps(dict(rows=rows,prior_sha=sha(P/'DIFFUSION.npz'),scope='81-node native proxy, 80 exact vertex energy-variance budgets, positive nearest edges, LP width sweep and minimum long-edge budget. Higher moments compared to prior NNLS proxy; physical photon transfer not established.'),indent=2,allow_nan=False)+'\n')
 print(json.dumps([dict(width=w,accepted=sum(r['feasible'] for r in rows if r['width']==w),cold=sum(r['feasible'] and not r['native_accepted'] for r in rows if r['width']==w),max_residual=max((r['max_relative_budget'] for r in rows if r['width']==w and r['feasible']),default=None)) for w in [1,2,3,4]],indent=2))
if __name__=='__main__':main()
