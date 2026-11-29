"""Actual local finite-paired gas-rate controls across the full represented history."""
from finite import *
def main():
 c=context(128);ref=P/'r118c4h_goal_adjoint/goal_q3_128_-0.5.npz';z=np.load(ref);he=z['he'];c.v=np.stack([np.interp(he,c.he,c.v[:,j]) for j in range(c.v.shape[1])],axis=1);c.he=he;M=Map(c,-.5);v=np.load(P/'r118c4t_paired_wide/FULL_FD_0.npz')['y'];inc=np.load(P/'r118c4q_full_gas_diffusion/COMPOSED.npz')['last'][:,:,0][:,c.src];I=np.stack([inc,inc*.5,inc/3]);ms=np.array([1.,.5,1/3]);rows=[];arr={}
 def native(s,a,w,I):
  w=w/w.sum();f,o,_=p.step(s,a,np.zeros_like(I[0]),w);jr=JumpResponse(s,a,w);F=[];O=[]
  for k in range(3):
   b,c0,g=jr.apply(I[k]);O.append(ms[k]*o+b+c0);F.append(ms[k]*f.dxHII_dln_a+g)
  return F[0],np.array(O)
 for i in [1,63,99,512,918,974,1773]:
  u=he[i];x,T=v[i]*[1.,3000.];s,HH,Tr=c.snap(u,x,T,c.zero);a,w=M.state(u)
  for kind in ['finite','tiny']:
   dx=1e-6 if kind=='finite' else 1e-15;dT=-.01 if kind=='finite' else -1e-14
   a1=a*(1+1e-4*np.arange(len(a))/len(a)) if kind=='finite' else a.copy();w1=w*(1+1e-4*np.cos(np.arange(len(w)))) if kind=='finite' else w.copy();dI=I*1e-4 if kind=='finite' else np.zeros_like(I)
   F,O,dF,dO=pair(c,s,a,w,a1,w1,I,dI,ms,dx,dT);F0,O0=native(s,a,w,I);r=dict(step=i,case=kind,base_gas_abs=abs(F-F0),base_out=rel(O,O0),dx=dx,dT=dT,delta_gas=dF,delta_out_norm=float(np.linalg.norm(dO)))
   if kind=='finite':
    s1,_,_=c.snap(u,x+dx,T+dT,c.zero);F1,O1=native(s1,a1,w1,I+dI);r.update(gas_abs=abs(dF-(F1-F0)),gas_rel=abs(dF-(F1-F0))/max(abs(dF),1e-300),out_rel=rel(dO,O1-O0))
    assert r['base_out']<1e-10 and r['out_rel']<1e-6 and r['gas_abs']<1e-10,r
   else:
    G=[];out=[]
    for k in range(3):
     _,_,gx,ox=xjvp(s,a,w,I[k],ms[k]);_,_,gt,ot,_,_=tjvp(c,s,a,w,I[k],T,ms[k]);G.append(gx*dx+gt*dT/T);out.append(ox*dx+ot*dT/T)
    r.update(gas_rel=abs(dF-G[0])/max(abs(dF),1e-300),out_rel=rel(dO,np.array(out)))
    assert r['out_rel']<1e-8 and r['gas_rel']<1e-7,r
   arr[f'{i}_{kind}_do']=dO;arr[f'{i}_{kind}_o']=O;rows.append(r);print(json.dumps(r),flush=True)
 (D/'LOCAL.json').write_text(json.dumps(dict(rows=rows,source_sha=sha(ref),scope='seven actual source snapshots, fixed Tr and H; finite x,T and angular/incident controls, tiny gas response vs prior analytic columns'),indent=2,allow_nan=False)+'\n');np.savez_compressed(D/'LOCAL.npz',**arr)
if __name__=='__main__':main()
