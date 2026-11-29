from pathlib import Path
import hashlib,json
D=Path(__file__).resolve().parent;P=D.parent;old=P/'r118c4ag_retarded_interface/coupled_live.py';s=old.read_text()
def sub(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a));s=s.replace(a,b)
sub('Native real/outer unknowns respond to continuum interior departure, no gas reroot.','Native real/outer states, HII and finite first-law thermal endpoints respond together.')
sub('from scipy.optimize import brentq','from scipy.optimize import brentq,root')
sub("sys.path.insert(0,str(Y));spec=", "sys.path.insert(0,str(D));from thermal import Moments\nsys.path.insert(0,str(Y));spec=")
sub('def run(mode,n,N,kind):','def run(mode,n,N,kind,thermal="fixed",substeps=1):\n assert thermal in ["fixed","thermal_zero","thermal_recoil","kinetic_zero","kinetic_recoil","firstlaw_probe"] and substeps in [1,2,4]\n original_N=N;liveT=thermal!="fixed";vig=Moments() if liveT else None;KT=1.5*k*3000/e')
sub("he=zz['u'];gas=zz['y'];assert N<=len(he)-1", "he=zz['u'];gas=zz['y'];assert N<=len(he)-1\n original_he=he.copy();original_gas=gas.copy()\n if substeps>1:\n  he=np.r_[np.concatenate([np.linspace(l,r,substeps,endpoint=False) for l,r in zip(he[:-1],he[1:])]),he[-1]];gas=PchipInterpolator(original_he,gas,axis=0)(he);N*=substeps")
sub("assert np.array_equal(g['u'],he)","assert np.array_equal(g['u'],original_he)")
sub("sh=CubicSpline(he,g['base_S'],axis=0);hh=CubicSpline(he,np.log(g['base_h']))","sh=CubicSpline(original_he,g['base_S'],axis=0);hh=CubicSpline(original_he,np.log(g['base_h']))")
sub('def fields(t,xlive=None):\n  T=float(Tm(t));','def fields(t,xlive=None,Tlive=None,dTlive=None):\n  T=float(Tm(t)) if Tlive is None else float(Tlive);')
sub('speed=nu0/d+faces*(1+.5*float(dTm(t))/T)','speed=nu0/d+faces*(1+.5*(float(dTm(t)) if dTlive is None else float(dTlive))/T)')
sub("xx=float(gas[0,0]);xs=[xx];led=[]", "xx=float(gas[0,0]);tt=float(gas[0,1]);xs=[xx];thetas=[tt];thled=[];led=[]")
sub('def trial(xnext):\n   blocks=[];', 'def trial(xnext,tnext=None):\n   tnext=float(gas[i,1]) if tnext is None else float(tnext)\n   assert 0<xnext<1 and tnext>0\n   blocks=[];')
sub("yy[0]=(1-f)*xx+f*xnext;Q,_=G.graph", "yy[0]=(1-f)*xx+f*xnext\n    if liveT:yy[1]=(1-f)*tt+f*tnext\n    Q,_=G.graph")
sub('fields(mid,(xx+xnext)/2);P0=', 'fields(mid,(xx+xnext)/2,3000*(tt+tnext)/2 if liveT else None,3000*(tnext-tt)/dt if liveT else None);P0=')
sub('full=fields(r)[4]+y','full=fields(r,xnext,3000*tnext if liveT else None,3000*(tnext-tt)/dt if liveT else None)[4]+y')
sub('return xnext-xx-dt*gf,(y,full,O,gf,fs,centre,materr,rr,C,Erow,pi,gg,ar,rate,d,bl,ix,at,ad,flux,F,f)', '''th=np.zeros(8)
   if liveT:
    xm=(xx+xnext)/2;Cg=1+m0.context.__globals__.get('unused',0)+ctx.model.f_he+xm
    Cg=1+ctx.model.f_he+xm
    Trl=Tr0*np.exp(-l)/3000;Trr=Tr0*np.exp(-r)/3000;Trm=Tr0*np.exp(-mid)
    Bc=m0.p.COMPTON_GAMMA_PER_T4_S_INV_K4*Trm**4/H(mid)*xm/Cg
    pred0,it0=vig.step(tt,Bc,dt,Trl,Trr);vm=vig.get(2+Bc,dt,0);wm=vig.get(2+Bc,dt,1)
    Eg=dt*.5*np.sum((x[:,None]-x[None,:])*flux)*h*d/e*scale;used=Eg if thermal.endswith('recoil') or thermal=='firstlaw_probe' else 0.
    part=KT*.5*(tt+tnext)*(xnext-xx);owned_part=part if thermal.startswith('kinetic_') else 0.;force=-(used+part-owned_part)/(KT*Cg*dt)
    pred=float(pred0[0])+force*vm;integ=float(it0[0])+force*wm
    du=KT*((1+ctx.model.f_he+xnext)*tnext-(1+ctx.model.f_he+xx)*tt)
    comp=KT*Cg*Bc*(dt*(Trl+Trr)/2-integ);adi=2*KT*Cg*integ
    th=np.array([tnext-pred,Eg,used,du,comp,adi,part,du-comp+adi+used-owned_part])
   return xnext-xx-dt*gf,(y,full,O,gf,fs,centre,materr,rr,C,Erow,pi,gg,ar,rate,d,bl,ix,at,ad,flux,F,f,th)''')
sub("z=brentq(lambda x:trial(x)[0],lo,hi,xtol=5e-15,rtol=1e-14);res,data=trial(z)", """if thermal=='firstlaw_probe':
    upper=min(Tr0*np.exp(-r)/3000,(2*Tr0*np.exp(-mid)/3000-tt),max(Ts)/3000)*(1-1e-12)
    samples=[]
    for temp in [max(min(Ts)/3000,upper-2/3000),upper-.25/3000,upper-.025/3000,upper-.0025/3000,upper]:
     try:
      xp=brentq(lambda q:trial(q,temp)[0],lo,hi,xtol=5e-15,rtol=1e-14);rx,dd=trial(xp,temp);rt=float(dd[-1][0]);Cg=1+ctx.model.f_he+(xx+xp)/2;Bc=m0.p.COMPTON_GAMMA_PER_T4_S_INV_K4*(Tr0*np.exp(-mid))**4/H(mid)*(xx+xp)/2/Cg;vm=vig.get(2+Bc,dt,0);need=rt*KT*Cg*dt/vm
      samples.append(dict(T_K=float(temp*3000),x=xp,Rx=rx,Rtheta=rt,kinetic_energy_needed_eV_H=float(need),photon_energy_eV_H=float(dd[-1][1]),modeled_particle_exchange_eV_H=float(dd[-1][6])))
     except Exception as exc:samples.append(dict(T_K=float(temp*3000),refusal=str(exc)))
    (D/'FIRSTLAW_BOUNDARY.json').write_text(json.dumps(dict(step=i,initial_T_K=tt*3000,upper_T_K=upper*3000,native_upper_T_K=Tr0*np.exp(-r),spectral_upper_T_K=float(max(Ts)),dt=dt,samples=samples,scope='fixed-temperature atomic/photon roots and finite thermal residual scan; no root-exclusion theorem'),indent=2)+chr(10));print('FIRSTLAW_BOUNDARY',samples,flush=True);status='BOUNDARY_PROBED';break
   if liveT:
    def residual(v):
     q,d0=trial(float(v[0]),float(v[1]));return np.array([q,d0[-1][0]])
    guess=np.array([xx+gas[i,0]-gas[i-1,0],tt+gas[i,1]-gas[i-1,1]])
    rr0=root(residual,guess,method='hybr',options={'xtol':1e-9})
    z,tsol=map(float,rr0.x);res,data=trial(z,tsol)
    if max(abs(res),abs(data[-1][0]))>5e-12:raise ValueError(('JOINT_ROOT',i,rr0.message,res,float(data[-1][0])))
   else:
    z=brentq(lambda x:trial(x)[0],lo,hi,xtol=5e-15,rtol=1e-14);res,data=trial(z);tsol=float(gas[i,1])""")
sub('except (ValueError,FloatingPointError) as ex:', 'except (ValueError,FloatingPointError,AssertionError) as ex:')
sub('y,full,O,gf,fs,centre,materr,rr,C,Erow,pi,gg,ar,rate,d,bl,ix,at,ad,flux,F,f=data','y,full,O,gf,fs,centre,materr,rr,C,Erow,pi,gg,ar,rate,d,bl,ix,at,ad,flux,F,f,th=data')
sub('xx=z;xs.append(xx)','xx=z;tt=tsol;xs.append(xx);thetas.append(tt);thled.append(th)')
sub("if i%128==0:print(mode,n,kind,i,'root_defect',root,'matrix',matrix,'recoil',np.sum(np.array(led)[:,0])*scale,flush=True)","""if i%128==0:
   print(mode,n,kind,thermal,substeps,i,'root_defect',root,'matrix',matrix,'recoil',np.sum(np.array(led)[:,0])*scale,'T',tt*3000,flush=True)
   np.savez_compressed(D/f'CHECKPOINT_{mode}_{n}_{original_N}_{thermal}_s{substeps}.npz',u=he[:len(ys)],gas_x=np.array(xs),gas_T=3000*np.array(thetas),dy=np.array(ys),ledger=np.array(led),thermal=np.array(thled),last=A[i-1])""")
sub("name=f'live_{mode}_{n}_{N}_{kind}'", "name=f'{mode}_{n}_{original_N}_{thermal}_s{substeps}'")
sub('restoration_relative=restore,','')
sub("scope='actual HII root with coupled continuum and causal retarded real/outer feedback; T and geometry prescribed, scalar interior outgoing closure; not autonomous thermal/geometry'", "scope='actual joint HII/thermal endpoint root and causal continuum/native feedback; prescribed geometry, scalar interior closure; finite Compton/adiabatic/recoil first law; kinetic energy provider explicitly identified by mode; atomic binding source omitted' if liveT else 'original C4AG prescribed-temperature HII root with spectral/time refinement'")
sub("res.update(final_x=xx,donor_final_x=float(gas[len(L),0]),delta_x=float(xx-gas[len(L),0]));np.savez_compressed", """res.update(final_x=xx,donor_final_x=float(gas[len(L),0]),delta_x=float(xx-gas[len(L),0]),thermal_mode=thermal,kinetic_energy_provider='K_T theta_mid Delta x; modeled mean thermal energy per net particle' if thermal.startswith('kinetic_') else 'none',substeps=substeps,original_requested=original_N,final_T_K=tt*3000,donor_final_T_K=float(gas[len(L),1])*3000,code_sha=sha(Path(__file__)),event_graph_sha=sha(NLP/'EVENT_GRAPH.npz'),thermal_code_sha=sha(D/'thermal.py'),abi_sha=json.loads((D/'SOURCE_ID.json').read_text())['abi_sha'])
 if liveT and len(thled):
  tharr=np.array(thled);gross=np.sum(abs(tharr[:,3:6]),axis=1)+abs(tharr[:,2]);ab=abs(tharr[:,7]);assert np.all((ab<5e-14)|(ab/np.maximum(gross,1e-300)<1e-8))
  res.update(thermal_root=float(max(abs(tharr[:,0]))),gas_energy_absolute=float(max(ab)),gas_energy_gross=float(max(ab/np.maximum(gross,1e-300))),gas_energy_cumulative=float(sum(tharr[:,7])),photon_gas_recoil_mismatch=float(sum(tharr[:,1]-tharr[:,2])),particle_capacity_energy=float(sum(tharr[:,6])),vig_calls=vig.calls,vig_refused=vig.refused,vig_relative_width=vig.width)
 np.savez_compressed""")
sub('gas_x=np.array(xs),u=he[:len(Z)]','gas_x=np.array(xs),gas_T=3000*np.array(thetas),thermal=np.array(thled),u=he[:len(Z)]')
sub("if __name__=='__main__':run(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4])", "if __name__=='__main__':run(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),'event',sys.argv[4],int(sys.argv[5]) if len(sys.argv)>5 else 1)")
s=s.replace("xm=(xx+xnext)/2;Cg=1+m0.context.__globals__.get('unused',0)+ctx.model.f_he+xm\n    Cg=1+ctx.model.f_he+xm", "xm=(xx+xnext)/2;Cg=1+ctx.model.f_he+xm")
# Avoid shadowing scipy.optimize.root with the existing maximum residual accumulator.
s=s.replace('from scipy.optimize import brentq,root','from scipy.optimize import brentq,root as nonlinear_root').replace("rr0=root(residual,guess", "rr0=nonlinear_root(residual,guess")
compile(s,str(D/'coupled_thermal.py'),'exec');(D/'coupled_thermal.py').write_text(s)
(D/'GENERATION.json').write_text(json.dumps({'source':str(old),'source_sha256':hashlib.sha256(old.read_bytes()).hexdigest(),'generated_sha256':hashlib.sha256(s.encode()).hexdigest(),'generator_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},indent=2)+'\n')
# Reproducible restoration of the exact donor ABI after cycle-local cleanup.
t=(P/'r118c4y_physical_owner/thermal.py').read_text().replace('import numpy as np,ctypes as ct,json,hashlib','import numpy as np,ctypes as ct,json,hashlib,gzip')
a="v=json.loads((D/'SOURCE_ID.json').read_text());p=Path(v['abi_path']);assert hashlib.sha256(p.read_bytes()).hexdigest()==v['abi_sha'];self.l=ct.CDLL(str(p));"
b="""v=json.loads((D/'SOURCE_ID.json').read_text());p=Path(v['abi_path'])
  if not p.exists():
   arc=D.parent/'r118c4x_thomson_feedback/libvig.so.gz';raw=gzip.decompress(arc.read_bytes());assert hashlib.sha256(raw).hexdigest()==v['abi_sha'];p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
  assert hashlib.sha256(p.read_bytes()).hexdigest()==v['abi_sha'];self.l=ct.CDLL(str(p));"""
assert a in t;t=t.replace(a,b);compile(t,str(D/'thermal.py'),'exec');(D/'thermal.py').write_text(t)
print('generated',len(s),len(t))
