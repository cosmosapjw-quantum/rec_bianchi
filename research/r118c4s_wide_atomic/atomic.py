"""Source-equivalent generalized angular atomic Schur block with arbitrary reversible diffusion graph."""
from pathlib import Path
import sys,json,numpy as np,hashlib,inspect
from dataclasses import replace
from scipy.linalg import solve_banded
D=Path(__file__).resolve().parent;P=D.parent;Q0=P/'r118c4q_full_gas_diffusion';R=P/'r118c4r_onset_wide'
sys.path.insert(0,str(Q0));from thermal import context,p,JumpResponse
from full_bianchi_hyrec.trajectory import full_2012_atomic_source as fs
from full_bianchi_hyrec.recoil import original_hyrec_native as nd
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(x,y):return float(np.linalg.norm(x-y)/max(np.linalg.norm(y),1e-300))
def generated():
 s=inspect.getsource(fs.populate_original_full_atomic)
 s=s.replace('def populate_original_full_atomic(','def populate_wide(').replace('incoming_virtual, incoming_lyman,','incoming_virtual, incoming_lyman, Q,')
 a=s.index('    diff=populate_original_hyrec_diffusion(');b=s.index('    ly_rate=',a)
 s=s[:a]+'''    vi=np.r_[np.arange(40),np.arange(41,81)]
    qvv=Q[np.ix_(vi,vi)].copy()
    out=-np.diag(qvv).copy()
    np.fill_diagonal(qvv,0.)
    off=np.zeros((311,311));off[100:180,100:180]=-qvv
    qc=np.zeros(311);qv=np.zeros(311)
    qc[100:180]=Q[40,vi];qv[100:180]=Q[vi,40]
    diff_out=np.zeros(311);diff_out[100:180]=out
'''+s[b:]
 s=s.replace('rr[1,1]+=diff.A2p_dn_s_inv+diff.A2p_up_s_inv','rr[1,1]+=-Q[40,40]')
 s=s.replace('gamma=-(Trv[0]+Trv[1])+a_up+a_dn','gamma=-(Trv[0]+Trv[1])+diff_out')
 a=s.index('    vv[1,START_DIFF+1:');b=s.index('    sv=vv[0]',a)
 s=s[:a]+'''    Tvr[1]-=qv
    Trv[1]-=qc
'''+s[b:]
 s=s.replace('return OriginalFullAtomicSnapshot(','return off, OriginalFullAtomicSnapshot(')
 (D/'generated.py').write_text(s)
 g=dict(vars(fs));exec(compile(s,str(D/'generated.py'),'exec'),g);return g['populate_wide']
def angular(s,off,a,w,I):
 w=w/w.sum();x1=1-s.xHII;pi0,_=fs._original_escape_factors(s.Dtau);gamma=pi0*s.Tvv[0]
 pi,tr=fs.accurate_escape_factors(s.Dtau[None,:]/a[:,None])
 inv=np.divide(pi,gamma[None,:],out=np.broadcast_to(1/(a[:,None]*s.Tvv[0]),pi.shape).copy(),where=gamma[None,:]>0);vv=1/(w@inv)
 L=fs.LYA_FACT_CM3*s.H_s_inv/(s.nH_cgs*x1);ly=w@(a[:,None]*I[:,311:]);br=s.sr-3*L*x1*s.incoming_lyman[::-1]*np.array([1.664786871919931,1.])+3*L*x1*ly[::-1]*np.array([1.664786871919931,1.])
 bv=vv*x1*(w@((1-pi)*I[:,:311]));cols=np.column_stack([bv,s.Tvr.T]);Z=cols/vv[:,None];M=off[100:180,100:180]+np.diag(vv[100:180]);Z[100:180]=np.linalg.solve(M,cols[100:180]);schur=s.Trr-s.Trv@Z[:,1:];r=np.linalg.solve(schur,br-s.Trv@Z[:,0]);v=Z[:,0]-Z[:,1:]@r
 rr=s.Trr@r+s.Trv@v-br;vr=s.Tvr.T@r+vv*v+off@v-bv;res=max(np.max(abs(rr)),np.max(abs(vr)))/max(np.max(abs(br)),np.max(abs(bv)),np.max(abs(vv*v)),1e-300)
 eq=np.divide(-(r@s.Tvr+off@v),x1*gamma,out=np.zeros(311),where=gamma>0);inc=I[:,:311];out=inc+(eq-inc)*tr;out[:,s.Dtau<=1e-30]=inc[:,s.Dtau<=1e-30]
 lyo=np.broadcast_to([r[1]/(3*x1),r[0]/x1*np.exp(-fs.E32_EV/s.Tr_eV),r[0]/x1*np.exp(-fs.E42_EV/s.Tr_eV)],(len(a),3))
 gas=(r@s.Beta_s_inv-np.sum(s.nH_cgs*(s.saha_ratio*x1*s.DAlpha_cgs+s.Alpha_cgs*(s.xe*s.xHII-s.saha_ratio*x1))))/s.H_s_inv
 # Offdiag nonpositive + positive escape yields a candidate M-matrix; calculate actual inverse Schur sign.
 return float(gas),np.c_[out,lyo],float(res),float(np.linalg.cond(schur)),float(np.min(np.linalg.eigvals(M).real)),r,v
def network(e,edge,g,T):
 pi=np.exp(-(e-e[40])/(T*nd.K_B_EV_K));pi[40]*=3;pi/=pi.sum();i,j=edge.T;co=g/(e[j]-e[i])**2;Q=np.zeros((81,81));Q[j,i]=co/pi[i];Q[i,j]=co/pi[j];np.fill_diagonal(Q,-Q.sum(axis=0));return Q
def main():
 gen=generated();c=context(128);f=P/'r118c4h_goal_adjoint/goal_q3_128_-0.5.npz';z=np.load(f);he=z['he'];v=z['rows'][:,1:3];c.v=np.stack([np.interp(he,c.he,c.v[:,j]) for j in range(c.v.shape[1])],axis=1);c.he=he
 import importlib.util
 sys.path.insert(0,str(P/'r118c4k_lambda_tangent'));spec=importlib.util.spec_from_file_location('prior_map',P/'r118c4k_lambda_tangent/rec.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);M=m.Map(c,-.5)
 ref=np.load(Q0/'COMPOSED.npz');inc=ref['last'][:,:,0][:,c.src];data=json.loads((Q0/'DIFFUSION.json').read_text());z=np.load(Q0/'DIFFUSION.npz');wide=np.load(R/'WIDE.npz');e=z['energy'];rows=[];arr={}
 for x in data['rows']:
  i=x['step'];ratio=x['ratio'];T=x['T'];u=he[i];xx=v[i,0];H=np.interp(u,c.ge,c.g['h'])*2.1842852410855023e-18;so=replace(c.model,H=H);a,w=M.state(u);key=f'{i}_{ratio:g}'
  edge=wide[key+'_w2'][:,:2].astype(int);g=wide[key+'_w2'][:,2];Q=network(e,edge,g,T)
  g0=z[key][:,1];Qn=network(e,np.c_[np.arange(80),np.arange(1,81)],g0,T)
  args=dict(z=np.expm1(-u),xHII=xx,xe=xx,Tm_K=T,incoming_virtual=c.zero[:311],incoming_lyman=c.zero[311:])
  off,s=gen(so,**args,Q=Q);off0,s0=gen(so,**args,Q=Qn)
  for name,I in [('zero',np.zeros_like(inc)),('represented_stock',inc)]:
   G,O,res,cond,emin,r1,v1=angular(s,off,a,w,I);G0,O0,res0,_,_,_,_=angular(s0,off0,a,w,I)
   planck=1/np.expm1(c.tab.energy_eV/s.Tr_eV);row=dict(step=i,ratio=ratio,incident=name,native_accepted=x['native_accepted'],gas=G,nnls_gas=G0,gas_relative=abs(G-G0)/max(abs(G0),1e-300),outgoing_relative=rel(O,O0),matrix_residual=res,nnls_matrix_residual=res0,schur_condition=cond,min_virtual_eigen=emin,min_full_ratio=float(np.min((O[:,:311]+planck)/planck)))
   if x['native_accepted']:
    sn,_,_=c.snap(u,xx,T,c.zero);pr,o,_=p.step(sn,a,np.zeros_like(I),w);jr=JumpResponse(sn,a,w);b,d,j=jr.apply(I);row.update(native_gas_gap=abs(G-pr.dxHII_dln_a-j)/max(abs(pr.dxHII_dln_a+j),1e-300),native_outgoing_gap=rel(O,o+b+d))
   assert res<1e-10 and res0<1e-10
   rows.append(row);arr[key+'_'+name]=np.r_[G,O.ravel()];arr[key+'_'+name+'_nnls']=np.r_[G0,O0.ravel()]
   print(json.dumps(row),flush=True)
 np.savez_compressed(D/'ATOMIC.npz',**arr)
 (D/'ATOMIC.json').write_text(json.dumps(dict(rows=rows,source_sha=sha(Path(fs.__file__)),wide_sha=sha(R/'WIDE.npz'),history_sha=sha(Q0/'COMPOSED.npz'),scope='source-generated general virtual diffusion block with original escape/real coupling semantics; 21 fixed snapshots, zero and represented terminal stock, not autonomous physical redistribution or replacement'),indent=2,allow_nan=False)+'\n')
if __name__=='__main__':main()
