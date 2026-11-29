from pathlib import Path
D=Path(__file__).resolve().parent;P=D.parent/'r118c4u_paired_atomic'
s=(P/'cold.py').read_text()
s=s.replace("P/'r118c4t_paired_wide'","P/'r118c4t_paired_wide'")
a=s.index("    low=np.where(edge[:,1]-edge[:,0]==1,1e-6,0.);");b=s.index("\n   else:",a)
s=s[:a]+'''    # Exact affine nearest-edge completion from one non-nearest conductance.
    near=edge[:,1]-edge[:,0]==1;long=~near;M1=M[:,near];Mi=np.rint(np.linalg.inv(M1));assert np.array_equal(M1@Mi,np.eye(80))
    bb=b.astype(np.longdouble);g0=Mi.astype(np.longdouble)@bb;sc=scale[near].astype(np.longdouble);margin=float(np.min(g0/sc));floor=min(1e-6,max(0.,-.1*margin));lo=floor*sc
    U=Mi@M[:,long];best=None
    for j0,v in enumerate(U.T):
     low=np.longdouble(0);high=np.longdouble(np.inf);ok=True
     for k in range(80):
      if v[k]<0:low=max(low,(lo[k]-g0[k])/(-v[k]))
      elif v[k]>0:high=min(high,(g0[k]-lo[k])/v[k])
      elif g0[k]<lo[k]:ok=False;break
     if ok and low<=high and low>=0 and (best is None or low<best[0]):best=(low,j0)
    if best is not None:
     t,j0=best;g=np.zeros(len(edge));g[near]=np.asarray(g0-U[:,j0]*t,float);g[np.flatnonzero(long)[j0]]=float(t);branch='width2_affine'
    else:
     low=np.where(near,floor,0.);cost=long*scale/b.sum();r=linprog(cost,A_eq=A,b_eq=np.ones(80),bounds=list(zip(low,np.full(len(edge),np.inf))),method='highs',options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9});assert r.success,(T,r.message);g=r.x*scale;branch='width2_lp'
    assert np.min(g)>=0 and np.max(abs(M@g/b-1))<1e-10
'''+s[b:]
s=s.replace("scope='128-step actual retarded owner with dynamical thermal midpoint and explicit external cold-bath cooling rate eta*Compton, eta ramps 1.5 to .3; not autonomous cosmological prediction'","scope='128-step cold-bath thermal owner with adaptive floor and exact affine nearest completion, fallback LP; not autonomous physical cosmology'")
s=s.replace("branch='native'\n  except FloatingPointError:","branch='native'\n   if kind=='wide' and np.max(abs(self.M[1]@g/b-1))>1e-12:raise FloatingPointError('native clipping exceeds exact budget tolerance')\n  except FloatingPointError:")
(D/'cold.py').write_text(s)
