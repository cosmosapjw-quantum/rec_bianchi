"""Source rebuilt finite H+gas control on actual seven snapshots."""
from finite_h import *
from dataclasses import replace
def main():
 c=context(128);ref=P/'r118c4h_goal_adjoint/goal_q3_128_-0.5.npz';z=np.load(ref);he=z['he'];c.v=np.stack([np.interp(he,c.he,c.v[:,j]) for j in range(c.v.shape[1])],axis=1);c.he=he;M=Map(c,-.5);v=np.load(P/'r118c4t_paired_wide/FULL_FD_0.npz')['y'];inc=np.load(P/'r118c4q_full_gas_diffusion/COMPOSED.npz')['last'][:,:,0][:,c.src];I=np.stack([inc,inc*.5,inc/3]);ms=np.array([1.,.5,1/3]);rows=[];arr={}
 def native(s,a,w,I):
  w=w/w.sum();f,o,_=p.step(s,a,np.zeros_like(I[0]),w);jr=JumpResponse(s,a,w);F=[];O=[]
  for k in range(3):
   b,c0,g=jr.apply(I[k]);O.append(ms[k]*o+b+c0);F.append(ms[k]*f.dxHII_dln_a+g)
  return F[0],np.array(O)
 for i in [1,63,99,512,918,974,1773]:
  u=he[i];x,T=v[i]*[1.,3000.];s,H,Tr=c.snap(u,x,T,c.zero);a,w=M.state(u)
  for eps in [1e-3,1e-5,-1e-5]:
   dx=eps*1e-3;dT=-abs(eps)*10;eh=eps
   f,o,df,do=pair(c,s,a,w,a,w,I,np.zeros_like(I),ms,dx,dT,eh);f0,o0=native(s,a,w,I)
   s1=fs.populate_original_full_atomic(replace(c.model,H=H*(1+eh)),z=np.expm1(-u),xHII=x+dx,xe=x+dx,Tm_K=T+dT,incoming_virtual=c.zero[:311],incoming_lyman=c.zero[311:]);f1,o1=native(s1,a,w,I)
   row=dict(step=i,eps=eps,base_out=rel(o,o0),gas_abs=float(abs(df-(f1-f0))),gas_rel=float(abs(df-(f1-f0))/max(abs(df),1e-300)),out_rel=rel(do,o1-o0),delta_gas=float(df),delta_out_norm=float(np.linalg.norm(do)));assert row['base_out']<1e-10 and row['gas_abs']<1e-10 and row['out_rel']<2e-6,row
   rows.append(row);arr[f'{i}_{eps:g}_out']=do;arr[f'{i}_{eps:g}_ref']=o1-o0;print(json.dumps(row),flush=True)
 (D/'LOCAL.json').write_text(json.dumps(dict(rows=rows,source_sha=sha(ref),scope='actual source rebuilt finite H,x,T controls, fixed Tr and angular/incident states'),indent=2,allow_nan=False)+'\n');np.savez_compressed(D/'LOCAL.npz',**arr)
if __name__=='__main__':main()
