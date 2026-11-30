"""Independent raw replay, including recovery from final JSON name-shadowing fault."""
from pathlib import Path
import sys,json,hashlib,math,re
import numpy as np
from scipy.constants import h,e,c
D=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def put(p,v):p.write_text(json.dumps(v,indent=2,allow_nan=False)+'\n')
def flow(C,x,y,N,Pi):
 a=N[:len(x)]/Pi[:len(x)];b=N[len(x):]/Pi[len(x):];F=C*(b[None,:]-a[:,None]);E=(x[:,None]-y[None,:])*F
 return math.fsum(F.ravel()),math.fsum(E.ravel()),math.fsum(abs(F).ravel()),math.fsum(abs(E).ravel()),np.r_[F.sum(1),-F.sum(0)]
def main(lane):
 p=D/f'GRAPH_{lane}.npz';z=dict(np.load(p));prior=D.parent/'r118c4am_cross_measure';s=D.parent/'r118c4ab_owner_decomposition';meta=json.loads((s/'OWNERS.json').read_text());ref=json.loads((prior/'CROSS_fine.json').read_text());ep=float(z['energy_offset_eV']);scale=float(z['scale']);n=int(z['inner_count']);xx=z['x'];x,y=xx[:n],xx[n:];C=z['C'];Pi=z['Pi'];N=z['N0'];groups=z['groups'];assert np.all(C>=0) and np.all(N>0) and np.all(Pi>0)
 assert np.all(np.diff(x)>0) and np.all(np.diff(y)>0) and np.max(x)<np.min(y[groups[n:]==37]) # blue outer
 assert np.array_equal(N,Pi*z['activity'])
 # independent equilibrium and physical weight calculation at exact snapshot
 from scipy.constants import k,physical_constants
 M=physical_constants['atomic mass constant'][0]*1.00782503223;nu_int=c/(1215.6701e-10);nu0=nu_int+h*nu_int**2/(2*M*c**2);dnu=nu_int*math.sqrt(2*k*meta['Tm']/M)/c;nu=nu0+dnu*xx
 P2=8*np.pi*dnu/c**3*nu**2*np.exp(-h*nu/(k*meta['Tm']))*z['wx']/meta['nH_m3'];assert np.max(abs(P2-Pi)/Pi)<2e-13
 diag=np.r_[C.sum(1),C.sum(0)]/Pi;T=10/diag.max();rows=[]
 for g,refrow in zip([35,36,37,38],ref['rows']):
  j=np.flatnonzero(groups[n:]==g);assert len(j)>0 and np.min(y[j])>refrow['interval'][0] and np.max(y[j])<refrow['interval'][1]
  cc=C[:,j];f1=cc*(z['activity'][n+j][None,:]-z['activity'][:n,None]);en=(x[:,None]-y[j][None,:])*f1;num=math.fsum(f1.ravel());energy=math.fsum(en.ravel())*ep;gross=math.fsum(abs(en).ravel())*ep
  rows.append(dict(side=refrow['side'],shell=refrow['shell'],interval=refrow['interval'],inner_nodes=n,outer_nodes=len(j),mass_per_H_s=float(cc.sum()),number_per_H_s=num,energy_eV_H_s=energy,gross_energy_eV_H_s=gross,prior_fine_energy_eV_H_s=refrow['energy_eV_H_s'],relative_prior_energy_difference=abs(energy-refrow['energy_eV_H_s'])/max(gross,1e-300),relative_prior_number_difference=abs(num-refrow['number_per_H_s'])/max(math.fsum(abs(f1).ravel()),1e-300)))
 led=[];old=None;n0=N/scale
 for k0 in [4,8,16,32]:
  v=z[f'N{k0}']/scale;l=z[f'ledger{k0}'];assert len(l)==k0 and min(v)>0
  dN=math.fsum(v)-math.fsum(n0);dE=math.fsum(xx*(v-n0));matter=float(l[-1,3]);assert abs(dN)<5e-12 and abs(dE+matter)<1e-10
  row=dict(steps=k0,seconds=T,photon_energy_change_eV_H=dE*ep*scale,matter_energy_eV_H=matter*ep*scale,number_defect=float(np.max(abs(l[:,0]))),energy_balance_normalized=float(np.max(abs(l[:,1]))),min_photon_per_H=float(np.min(v)*scale))
  if old is not None:row['state_delta_L1_previous']=float(np.sum(abs(v-old)))
  led.append(row);old=v
 clos=[]
 for label,v in [('initial',N),('final32',z['N32'])]:
  w=z[label+'_reconstructed_N'];assert np.all(w>0);d0=[];d1=[]
  for g in np.unique(groups):
   j=groups==g;m=math.fsum(v[j]);r=math.fsum(w[j]);u=math.fsum(xx[j]*v[j]);ur=math.fsum(xx[j]*w[j]);d0.append(abs(m-r)/m);d1.append(abs(u-ur)/(m*(xx[j].max()-xx[j].min())))
  assert max(d0)<2e-12 and max(d1)<2e-10
  nu,en,gn,ge,flux=flow(C,x,y,v,Pi);nr,er,_,_,fr=flow(C,x,y,w,Pi)
  assert abs(math.fsum(flux))<1e-12*max(gn,1e-300)
  assert abs(math.fsum(xx*flux)-en)<1e-12*max(ge,1e-300)
  clos.append(dict(state=label,bins=len(np.unique(groups)),node_count=len(xx),number_moment_max_relative=max(d0),centered_first_moment_max_absolute=max(d1),number_flux_relative=abs(nr-nu)/max(gn,1e-300),energy_flux_relative=abs(er-en)/max(ge,1e-300),number_flux_per_H_s=nu,energy_flux_eV_H_s=en*ep,compressed_energy_flux_eV_H_s=er*ep))
 log=D/('COARSE.log' if lane=='coarse' else 'FINE.log');text=log.read_text();matches=re.findall(r'panels (\d+) seconds ([0-9.]+)',text);panels=int(matches[-1][0]);assert panels==1860
 out=dict(lane=lane,rows=rows,nodes=len(xx),inner=n,panels=panels,max_exit_per_s=float(diag.max()),steps=led,closures=clos,source_sha=sha(s/'OWNERS.npz'),temperature=meta['Tm'],neutral=meta['nHI_m3'],nH=meta['nH_m3'],raw_sha=sha(p),quadrature_seconds_at_last_panel=float(matches[-1][1]),execution_log_sha=sha(log),recovery='actual quadrature and all BE/moment assertions passed to raw NPZ; original final JSON serializer shadowed source path by Pi/scale; independent raw replay, no kernel rerun',scope='frozen physical cross-only event-node graph; positive stock and material energy ledger; actual one source snapshot; no coupled native owner or matter thermal feedback')
 dest=D/f'GRAPH_{lane}.json'
 if dest.exists():assert json.loads(dest.read_text())['raw_sha']==out['raw_sha'];dest=D/f'GRAPH_{lane}_REPLAY.json'
 put(dest,out);print(json.dumps(out,indent=2),flush=True)
if __name__=='__main__':main(sys.argv[1])
