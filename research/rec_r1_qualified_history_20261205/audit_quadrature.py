"""An unresolved subcell feature is invisible to a local quadrature indicator."""
from fractions import Fraction as F
import json, math
from optical_readout import optical_depth

roots = [F(i,4) for i in range(5)]
def weight(t):
    return math.prod(t-float(r) for r in roots)**2
coef = [F(1)]
for r in roots*2:
    new = [F(0)]*(len(coef)+1)
    for i,c in enumerate(coef):
        new[i] -= r*c
        new[i+1] += c
    coef = new
exact = sum(c/F(i+1) for i,c in enumerate(coef))
sampled,info = optical_depth([(0,1),(1,1)],weight,1e-12)
split,_ = optical_depth([(0,1),(.125,1),(1,1)],weight,1e-14)
assert sampled==0 and exact>0 and abs(split-float(exact))<1e-14
print(json.dumps({'unsplit_value':sampled, 'unsplit_indicator':info['summed_asymptotic_indicator'],
    'exact_integral':str(exact),'resolved_mesh_value':split,'scope':'asymptotic indicator; known interfaces or independent physical scale resolve sampling alias'},indent=2))
