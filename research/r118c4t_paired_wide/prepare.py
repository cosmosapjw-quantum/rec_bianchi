from pathlib import Path
D=Path(__file__).resolve().parent;P=D.parent/'r118c4s_wide_atomic'
s=(P/'full.py').read_text()
def ch(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b)
ch('ys=[y.copy()];dys=[dy.copy()]','ys=[y.copy()];dys=[dy.copy()];increments=[]')
ch('y=yn;ys.append(y.copy())','y=yn;ys.append(y.copy());increments.append(dx)')
ch("else:np.savez_compressed(D/(tag+'.npz'),u=he,y=ys,last=A[-1],limits=np.array(lims))","else:np.savez_compressed(D/(tag+'.npz'),u=he,y=ys,last=A[-1],limits=np.array(lims),increments=np.array(increments))")
ch("np.savez_compressed(D/f'CHECKPOINT_{delta:g}.npz',u=he[:i+1],y=np.array(ys),last=A[i-1],limits=np.array(lims))","np.savez_compressed(D/f'CHECKPOINT_{delta:g}.npz',u=he[:i+1],y=np.array(ys),last=A[i-1],limits=np.array(lims),increments=np.array(increments))")
# Reproduce source runner without duplicating old local captures.
ch("if i in [1,98,99,100]:np.savez_compressed(D/f'LOCAL_{delta:+g}_{i}.npz',co=co,U=U,gas=yn,clock=np.array([l,r]))","if i in [99,100]:print('onset cell',i,'incoming norm',np.linalg.norm(U),flush=True)")
(D/'full.py').write_text(s)
