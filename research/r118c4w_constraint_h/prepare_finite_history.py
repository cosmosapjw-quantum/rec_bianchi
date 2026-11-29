"""Full live-relative-H history variant with actual finite high-order positivity reconstruction."""
from pathlib import Path
D=Path(__file__).resolve().parent;s=(D/'history.py').read_text()
s=s.replace('("constraint","shear","fixed")','("constraint","shear","fixed","finite_constraint")')
s=s.replace("kind=='constraint'","kind in ('constraint','finite_constraint')")
a=s.index('  for q0 in ls:');b=s.index('  DA[i-1]=dc;',a)
s=s[:a]+'''  # Reconstruct the perturbed polynomial on every represented cell; keep the linear first three moments as paired increments.
  if mode=='finite_constraint':
   co1,ls1,mi1=reconstruct(O+dO,fr);dc[...,3:]=co1[...,3:]-co[...,3:]
   mipos=min(mipos,mi1)
   for q0 in ls:
    ray,ch=map(int,q0[:2]);hi,diag=analytic(O[:,ray,ch],fr[ch],dO[:,ray,ch],co[ray,ch]);dg=float(np.linalg.norm(dc[ray,ch,3:]-hi)/max(np.linalg.norm(hi),1e-300));act.append(dict(step=i,ray=ray,channel=ch,finite=True,relative_to_directional=dg,perturbed_min_positive=mi1))
   for q0 in ls1:
    if tuple(q0[:2]) not in {tuple(q[:2]) for q in ls}:act.append(dict(step=i,ray=int(q0[0]),channel=int(q0[1]),new_active=True))
  else:
   for q0 in ls:
    ray,ch=map(int,q0[:2]);hi,diag=analytic(O[:,ray,ch],fr[ch],dO[:,ray,ch],co[ray,ch]);dc[ray,ch,3:]=hi;act.append(dict(step=i,ray=ray,channel=ch,analytic=True))
'''+s[b:]
s=s.replace("scope='finite paired H,x,T,geometry and incident source coefficients; relative Hamiltonian closure with prescribed shear/coframe and rest of matter, not autonomous Einstein evolution; limiter response linearized on active branches'","scope='finite paired H,x,T,geometry and incident source coefficients; relative Hamiltonian closure with prescribed shear/coframe and rest of matter; actual finite positivity reconstruction, not autonomous Einstein evolution'")
# all step records include perturbed positivity
s=s.replace('min_positive=float(mi),limiter_count=len(ls)','min_positive=float(min(mi,mi1) if mode=="finite_constraint" else mi),limiter_count=len(ls),perturbed_limiter_count=(len(ls1) if mode=="finite_constraint" else len(ls))')
(D/'finite_history.py').write_text(s)
