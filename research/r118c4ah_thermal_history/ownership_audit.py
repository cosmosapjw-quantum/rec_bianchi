"""Separate native centre/interior and exterior/interior edge ownership exactly.
Tests native population-generator identities; no native finite-volume photon claim.
"""
from pathlib import Path
import sys,importlib.util,numpy as np,json,hashlib
D=Path(__file__).resolve().parent;sys.path.insert(0,str(D));import thermal
sp=importlib.util.spec_from_file_location('m',D/'coupled_thermal.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
def main():
 ctx=m.m0.context(128);G=m.m0.Graph(ctx);z=np.load(m.Y/'physical_updated.npz');rows=[];arrays={}
 for idx in [0,886,1773]:
  T=float(z['y'][idx,1]*3000);Q,st=G.graph(T,'wide');cut=m.mask(Q,'cut');retain=m.mask(Q,'retain');delta=retain-cut;off=delta.copy();np.fill_diagonal(off,0);assert off.min()>=0
  centre=np.zeros_like(off);centre[40,:]=off[40,:];centre[:,40]=off[:,40];outer=off-centre
  for v in [centre,outer]:np.fill_diagonal(v,-v.sum(0))
  den=max(np.max(abs(delta)),1e-300);gap=float(np.max(abs(delta-centre-outer))/den);cons=float(max(np.max(abs(centre.sum(0))),np.max(abs(outer.sum(0))))/den)
  assert max(gap,cons)<1e-13
  pi=np.exp(-(G.e-G.e[40])/(T*m.m0.nd.K_B_EV_K));pi[40]*=3;pi/=pi.sum();u=pi*(1+.1*np.sin(np.arange(81)));I=m.iv;J=np.setdiff1d(np.arange(81),I)
  currents=[]
  for name,v in [('centre',centre),('exterior',outer)]:
   iu,ju=np.nonzero(np.triu(v-np.diag(v.diagonal()),1));curr=v@u;currents.append(dict(owner=name,edges=list(zip(iu.tolist(),ju.tolist())),interior_current=float(curr[I].sum()),complement_current=float(curr[J].sum()),population_conservation_relative=float(abs(curr.sum())/max(np.sum(abs(curr)),1e-300)),equilibrium_current_gross=float(np.linalg.norm(v@pi)/max(np.linalg.norm(abs(v)@pi),1e-300))))
  rows.append(dict(state=idx,T_K=T,graph=st,delta_split_relative=gap,column_conservation=cons,currents=currents));arrays[str(idx)+'_centre']=centre;arrays[str(idx)+'_exterior']=outer;arrays[str(idx)+'_pi']=pi
 res=dict(rows=rows,interior_graph_ids=I.tolist(),centre_graph_id=40,scope='exact native generator decomposition and native population flux checks at actual donor temperatures; test probe pi*(1+0.1sin i), not measured physical photon currents',code_sha=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
 np.savez_compressed(D/'OWNERSHIP.npz',**arrays);(D/'OWNERSHIP.json').write_text(json.dumps(res,indent=2)+'\n');print(json.dumps(res,indent=2))
if __name__=='__main__':main()
