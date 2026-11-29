"""Construct controlled quasi-steady real-2p/continuum matching on previous exact history."""
from pathlib import Path
import hashlib,json
D=Path(__file__).resolve().parent;Y=D.parent/'r118c4ai_capture_energy'
s=(Y/'coupled.py').read_text();edits=[]
def edit(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b);edits.append(dict(old=a,new=b))
edit('ii=I+2;oo=np.setdiff1d(np.arange(313),ii)','ii=np.r_[I+2,1];oo=np.setdiff1d(np.arange(313),ii)')
edit('from capture_moments import stage_kinetic','from capture_moments import stage_kinetic')
edit('def affine_block(s,off,a,w,J,ms):','def affine_block(s,off,a,w,J,ms):')
# Remove explicit Lyalpha escape and its incoming term from 2p row; central photon advection has its own owner.
edit(' Aoo=A[np.ix_(oo,oo)];',' A[1,1]-=Lya;rhs[1]-=3*Lya*x1*ly[:,0]\n Aoo=A[np.ix_(oo,oo)];')
edit('lu=splu(csc_matrix(Aoo/sc[:,None]));b=lu.solve(np.c_[rhs[oo],-Aoi*x1*FS]/sc[:,None])','''weights=np.r_[np.ones(8),3.];lu=splu(csc_matrix(Aoo/sc[:,None]));b=lu.solve(np.c_[rhs[oo],-Aoi*(x1*FS*weights)[None,:]]/sc[:,None])''')
edit('Z1=np.zeros((313,8));Z1[oo]=b[:,3:];Z1[ii]=np.eye(8)*x1*FS','Z1=np.zeros((313,9));Z1[oo]=b[:,3:];Z1[ii]=np.diag(x1*FS*weights)')
edit(' F0=phys(Z0)[I,0]/s.H_s_inv;F1=phys(Z1)[I]*ms[0]/s.H_s_inv',' F0=np.r_[phys(Z0)[I,0],rhs[1,0]-A[1]@Z0[:,0]]/s.H_s_inv;F1=np.vstack([phys(Z1)[I],-A[1]@Z1])*ms[0]/s.H_s_inv')
edit('out[:,:,I]=ms[:,None,None]*f[None,None,:]*FS','out[:,:,I]=ms[:,None,None]*f[None,None,:8]*FS')
edit('return o,float(gas[0]),err,phys(z)[I,0]/s.H_s_inv,r[:,0],v[:,0]','''src=np.r_[phys(z)[I,0],rhs[1,0]-A[1]@z[:,0]]/s.H_s_inv
  cgap=float(abs(r[1,0]-3*x1*FS*f[8]*ms[0])/max(abs(r[1,0]),abs(3*x1*FS*f[8]*ms[0]),1e-300))
  # Independently form the retained real 2p row directly from original snapshot minus native Ly-alpha escape/incoming.
  csource=(ms[0]*s.sr[1]-(s.Trr[1]@r[:,0]+s.Trv[1]@v[:,0]-Lya*r[1,0]))/s.H_s_inv
  assert cgap<1e-12 and abs(csource-src[8])<=1e-10*max(abs(csource),abs(src[8]),1e-300)
  return o,float(gas[0]),err,src,r[:,0],v[:,0],cgap''')
# Actual frequency, not BASS resonance frequency.
edit("nu=np.load(R/'r118c4ab_owner_decomposition/OWNERS.npz')['nu'];E=ctx.tab.energy_eV","nu=np.load(R/'r118c4ab_owner_decomposition/OWNERS.npz')['nu'];E=ctx.tab.energy_eV;nu_c=m0.nd.E21_EV*e/h;freq=np.r_[nu[I],nu_c]")
edit('F0=np.zeros(8);F1=np.zeros((8,8))','F0=np.zeros(9);F1=np.zeros((9,9))')
edit('q=mask(Q,mode);off,s=build(q);','q=mask(Q,\'cut\' if mode==\'center_match_cut\' else \'outer\');off,s=build(q);')
edit('P0=hats(x,(nu[I]-nu0)/d);','P0=hats(x,(freq-nu0)/d);')
edit('thled=[];interfaces=[];kinrows=[];','thled=[];interfaces=[];kinrows=[];centerrows=[];')
edit('O=0.;gf=0.;fs=0.;centre=0.;materr=0.;','O=0.;gf=0.;fs=0.;centre=0.;materr=0.;cg=0.;')
edit('o,gf0,err,fout,rv,vv=fin(f);O+=o;gf+=gf0;materr=max(materr,err);fs+=fout;centre+=rv[1]','o,gf0,err,fout,rv,vv,cgap=fin(f);O+=o;gf+=gf0;materr=max(materr,err);fs+=fout;centre+=rv[1];cg=max(cg,cgap)')
edit('return xnext-xx-dt*gf,(y,full,O,gf,fs,centre,materr,rr,C,Erow,pi,gg,ar,rate,d,bl,ix,at,ad,flux,F,f,th,inter,kin2*dt)','''dep=P0@F
   nc=abs(math.fsum(dep)-math.fsum(F))/max(math.fsum(abs(F)),1e-300)
   en=abs(math.fsum((nu0+d*x)*dep)-math.fsum(freq*F))/(nu0*max(math.fsum(abs(F)),1e-300))
   assert max(nc,en)<1e-12
   cr=np.array([F[8],f[8]*FS,centre,cg,nc,en,(nu_c-nu0)/d,dt*F[8]*h*nu_c/e])
   return xnext-xx-dt*gf,(y,full,O,gf,fs,centre,materr,rr,C,Erow,pi,gg,ar,rate,d,bl,ix,at,ad,flux,F,f,th,inter,kin2*dt,cr)''')
edit('flux,F,f,th,inter,kin2=data','flux,F,f,th,inter,kin2,cr=data')
edit('interfaces.append(inter);kinrows.append(kin2)','interfaces.append(inter);kinrows.append(kin2);centerrows.append(cr)')
edit("name=f'{mode}_{n}_{original_N}_{thermal}_s{substeps}'","name=f'{mode}_{n}_{original_N}_{thermal}_s{substeps}'")
edit('interface=np.array(interfaces),kinetic=','interface=np.array(interfaces),center=np.array(centerrows),kinetic=')
edit("scope='actual joint HII/thermal endpoint root and causal continuum/native feedback; prescribed geometry, scalar interior closure; finite Compton/adiabatic/recoil first law; kinetic energy provider explicitly identified by mode; atomic binding source omitted' if liveT else 'original C4AG prescribed-temperature HII root with spectral/time refinement'","scope='conditional quasi-steady 2p departure matching to continuum at actual native Lyalpha frequency; removes native Lyalpha Sobolev escape+incident pair; prescribed T and geometry; scalar Wien reference, no autonomous or polarized claim'")
edit(' if liveT and len(thled):',' if len(centerrows):\n  crr=np.array(centerrows);res.update(center_photon_number=float(np.diff(he[:len(L)+1])@crr[:,0]),center_photon_energy_eV_H=float(crr[:,7].sum()),center_mode_offset_min=float(crr[:,6].min()),center_mode_offset_max=float(crr[:,6].max()),center_match_max=float(crr[:,3].max()),hat_number_max=float(crr[:,4].max()),hat_energy_max=float(crr[:,5].max()))\n if liveT and len(thled):')
(D/'center.py').write_text(s)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
(D/'GENERATION.json').write_text(json.dumps(dict(source_sha=sha(Y/'coupled.py'),generated_sha=sha(D/'center.py'),edits=edits,center_frequency='E21_EV*e/h, not BASS nu_abs'),indent=2)+'\n')
