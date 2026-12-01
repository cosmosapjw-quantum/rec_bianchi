"""Same gas, same geometry and endpoint: distinguish central stock from retarded history."""
import numpy as np,sys,json,time,math
from pathlib import Path
import causal_preparation as m
D=Path(__file__).resolve().parent

def run(label):
 source=D/label;raw=np.load(source/'RESULT.npz');j=json.loads((source/'RESULT.json').read_text());assert m.sha(source/'RESULT.npz')==j['raw_sha'];n=j['n'];assert j['accepted']>=n
 he=raw['clock'];p=m.HotProblem(None,True);geo=m.geometry_and_graph(p,he);p.gas=np.c_[raw['xref'],raw['tref']/3000];p.hist={'gas_T':raw['tref']}
 xp=float(raw['x'][n]);tp=float(raw['T_K'][n]/3000);yp=raw['dy'][n].copy();A=np.zeros((len(he)-1,p.nr,314,7));A[:n]=raw['history'][:n];AZ=np.zeros_like(A);i=n+1
 # Recorded history coefficients already carry actual occupation units.
 out=dict(scope='identical gas/clock, compare prepared central stock and causal incoming history, one actual next step',source=label,raw_sha=j['raw_sha'],xp=xp,Tp_K=3000*tp,physical_max_departure_occupation=float(np.max(abs(A[:n]))),old_summary_extra_FS_error=j['pre']['max_departure_occupation'],FS=p.FS,rows=[])
 for tag,y,aa in [('both',yp,A),('stock_only',yp,AZ),('history_only',np.zeros_like(yp),A),('neither',np.zeros_like(yp),AZ)]:
  v,f=m.solve_step(p,i,xp,tp,y,aa,'capture',float(raw['xref'][i]),float(raw['tref'][i]/3000))
  row=dict(case=tag,status='COMPLETE' if v is not None else 'REFUSED',failure=f)
  if v is not None:
   z=v['z'];row.update(x=v['x'],T_K=3000*v['theta'],thermal=z['thermal'],gas_residual=z['res'],min_stock=z['minimum'],number_ledger=z['number_ledger'],energy_ledger=z['energy_ledger'],stock=float(math.fsum(z['y'])*p.scale),blue=z['blue'])
  out['rows'].append(row);print(label,tag,row['status'],row.get('x'),row.get('T_K'),flush=True)
 m.put(source/'MATCHED.json',out)
if __name__=='__main__':run(sys.argv[1])
