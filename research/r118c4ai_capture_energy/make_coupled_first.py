from pathlib import Path
import json,hashlib
D=Path(__file__).resolve().parent;Y=D.parent/'r118c4ah_thermal_history'
s=(Y/'coupled_thermal.py').read_text();edits=[]
def edit(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b);edits.append(dict(old=a,new=b))
edit('from thermal import Moments','from thermal import Moments\nfrom capture_moments import stage_kinetic')
edit('def mask(Q,mode):','def mask(Q,mode):')
edit("elif mode!='restore':raise ValueError(mode)","elif mode in ['centre','outer']:\n  q[np.ix_(iv,iv)]=0.\n  for i in iv:\n   for j in np.setdiff1d(np.arange(81),iv):\n    if (j==40)!=(mode=='centre'):q[i,j]=q[j,i]=0.\n elif mode!='restore':raise ValueError(mode)")
edit('"kinetic_recoil","firstlaw_probe"','"kinetic_recoil","firstlaw_probe","capture_recoil","capture_probe"')
edit('original_N=N;liveT=thermal!="fixed";','original_N=N;liveT=thermal!="fixed";')
edit("x=zs[0][f'x{n}'];","x=zs[0][f'x{n}'];")
# Extend only actual source-owned calibrated temperature bracket in capture branch.
edit('q0=np.load(P/\'POSITIVE.npz\');q1=',"""if thermal.startswith('capture_'):
  hot=B/'r118c4ai_resolution/hot_guard/EVENT.npz';qhot=np.load(hot);st.append(dict(name='hot_guard',T=float(qhot['temperature'])));zs.append(qhot);Ts=np.r_[Ts,float(qhot['temperature'])]
 q0=np.load(P/'POSITIVE.npz');q1=""")
edit("S=z[f'S{n}'] if kind=='weak' else q0", "S=z[f'S{n}'] if kind=='weak' or state['name']=='hot_guard' else q0")
edit('blocks.append(fin)','blocks.append((fin,s,m0.mass[0,j],Q))')
edit('thled=[];led=[];','thled=[];interfaces=[];kinrows=[];led=[];')
edit('O=0.;gf=0.;fs=0.;centre=0.;materr=0.','O=0.;gf=0.;fs=0.;centre=0.;materr=0.;kin=0.;kin2=np.zeros(2);inter=np.zeros((2,3))')
edit('for fin in blocks:\n     o,gf0,err,fout,rv,vv=fin(f);O+=o;gf+=gf0;materr=max(materr,err);fs+=fout;centre+=rv[1]',"""for fin,s,ms,Q in blocks:
     o,gf0,err,fout,rv,vv=fin(f);O+=o;gf+=gf0;materr=max(materr,err);fs+=fout;centre+=rv[1]
     if thermal.startswith('capture_'):
      zkin,z2=stage_kinetic(ctx.model.table,s,ms,rv);kin+=zkin;kin2+=z2
     # Actual stage-averaged real/virtual departure, in native population coordinates.
     vv0=np.insert(vv[100:180],40,rv[1]);cut=mask(Q,'cut');retain=mask(Q,'retain');dif=retain-cut;np.fill_diagonal(dif,0)
     cen=np.zeros_like(dif);cen[40,:]=dif[40,:];cen[:,40]=dif[:,40];ext=dif-cen
     for k0,M0 in enumerate([cen,ext]):
      np.fill_diagonal(M0,-M0.sum(0));cur=M0@vv0/s.H_s_inv
      inter[k0,0]+=cur[iv].sum();inter[k0,1]+=cur.sum()-cur[iv].sum();inter[k0,2]+=np.sum(abs(cur))""")
edit("or thermal=='firstlaw_probe' else 0.","or thermal in ['firstlaw_probe','capture_probe'] else 0.")
edit("owned_part=part if thermal.startswith('kinetic_') else 0.;","owned_part=part if thermal.startswith('kinetic_') else dt*kin if thermal.startswith('capture_') else 0.;")
edit('flux,F,f,th)','flux,F,f,th,inter,kin2*dt)')
edit("if thermal=='firstlaw_probe':","if thermal in ['firstlaw_probe','capture_probe']:")
edit("upper=min(Tr0*np.exp(-r)/3000,(2*Tr0*np.exp(-mid)/3000-tt),max(Ts)/3000)*(1-1e-12)","upper=min(Tr0*np.exp(-r)/3000,(2*Tr0*np.exp(-mid)/3000-tt),max(Ts)/3000)*(1-1e-12)")
edit('rt=float(dd[-1][0])','rt=float(dd[-3][0])')
edit('float(dd[-1][1])','float(dd[-3][1])')
edit('float(dd[-1][6])','float(dd[-3][6]),effective_kinetic_eV_H=float(dd[-1].sum())')
edit("(D/'FIRSTLAW_BOUNDARY.json')","(D/(thermal.upper()+'_BOUNDARY.json'))")
edit('return np.array([q,d0[-1][0]])','return np.array([q,d0[-3][0]])')
edit('abs(data[-1][0])','abs(data[-3][0])')
edit('float(data[-1][0])','float(data[-3][0])')
edit('flux,F,f,th=data','flux,F,f,th,inter,kin2=data')
edit('thled.append(th)','thled.append(th);interfaces.append(inter);kinrows.append(kin2)')
edit("kinetic_energy_provider='K_T theta_mid Delta x; modeled mean thermal energy per net particle' if thermal.startswith('kinetic_') else 'none'","kinetic_energy_provider='effective successful capture and reciprocal inverse; fixed Tr radiative probabilities; no return-to-continuum loop' if thermal.startswith('capture_') else 'K_T theta_mid Delta x' if thermal.startswith('kinetic_') else 'none'")
edit('thermal=np.array(thled),u=he[:len(Z)]','thermal=np.array(thled),interface=np.array(interfaces),kinetic=np.array(kinrows),u=he[:len(Z)]')
# Unique last coefficient for checkpoints saved in results; do not generate redundant periodic snapshots.
a=s.index('   np.savez_compressed(D/f\'CHECKPOINT_');b=s.index('\n',a);s=s[:a]+s[b:]
# Restore donor runtime into new own directory
(D/'coupled.py').write_text(s)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
(D/'GENERATION.json').write_text(json.dumps(dict(source_sha=sha(Y/'coupled_thermal.py'),generated_sha=sha(D/'coupled.py'),edits=edits),indent=2)+'\n')
