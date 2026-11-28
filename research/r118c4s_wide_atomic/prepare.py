from pathlib import Path
D=Path(__file__).resolve().parent;P=D.parent/'r118c4r_onset_wide'
s=(P/'prefix.py').read_text()
def ch(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b)
ch('N=128;c=context(128)','N=1773;c=context(128)')
ch("if i%128==0:print(mode,delta,i,'limited',len(lims),'x',y[0],flush=True)","if i%128==0:\n   print(mode,delta,i,'limited',len(lims),'x',y[0],flush=True);np.savez_compressed(D/f'CHECKPOINT_{delta:g}.npz',u=he[:i+1],y=np.array(ys),last=A[i-1],limits=np.array(lims))")
ch("tag='TANGENT' if mode=='tangent' else f'SMALL_FD_{delta:g}'","tag='TANGENT' if mode=='tangent' else f'FULL_FD_{delta:g}'")
(D/'full.py').write_text(s)
