"""Run the REC reference optical readout and independent quadrature controls."""
import csv, json, math, sys
from optical_readout import optical_depth
with open(sys.argv[1]) as f:
    history=sorted((float(r['z']),float(r['xe'])) for r in csv.DictReader(f) if 950<=float(r['z'])<=1250)
assert len(history)==301
# Only this comparison uses the original reference H, n_H, zero relative tilt.
tcmb=2.7255
n0=11.223846333047*0.0224*(1-0.2454)
om,od=0.14309694000000003,0.31113726660800006
rad=4.48162687719e-7*tcmb**4*(1+0.227107317660239*3.03821934419124)
def weight(z):
    a=1+z
    hubble=3.2407792896393e-18*math.sqrt(om*a**3+rad*a**4+od)
    return 299792458.*6.6524587321e-29*n0*a*a/hubble
results=[]
for tol in (1e-6,1e-9,1e-12):
    value, info=optical_depth(history,weight,tol)
    results.append({'absolute_indicator_budget':tol,'tau':value,**info})
# Symmetric four-point Gauss-Legendre on each native interpolation cell.
g4=[(-0.8611363115940526,0.34785484513745385),(-0.3399810435848563,0.6521451548625461),
    (0.3399810435848563,0.6521451548625461),(0.8611363115940526,0.34785484513745385)]
independent=math.fsum((b-a)*0.5*w*weight((a+b)/2+u*(b-a)/2)*
    ((1-u)*x/2+(1+u)*y/2) for (a,x),(b,y) in zip(history,history[1:]) for u,w in g4)
assert abs(results[-1]['tau']-independent)<1e-11
flat,fi=optical_depth([(0,1),(1,3)],2.)
assert flat==4 and fi['method']=='exact_affine_stock'
# A varying continuous weight with known primitive forces actual refinement.
vary,vi=optical_depth([(0,1),(1,1)],lambda s:math.exp(8*(s-1)),1e-11)
vref=-math.expm1(-8)/8
assert abs(vary-vref)<1e-11 and vi['subdivisions']>0
try:
    optical_depth([(0,1),(1,1)],lambda s:math.exp(8*(s-1)),1e-13,evaluations=5)
except RuntimeError:
    exhausted=True
else:
    raise AssertionError('failure route did not fire')
print(json.dumps({'physical_scope':'reference FLRW opacity readout of supplied HyRec stock only',
    'redshift':[950,1250],'cells':len(history)-1,'reference_tau_gauss4':independent,
    'measured':results,'finite_curve_control':{'value':vary,'analytic':vref,**vi},
    'affine_control':{'value':flat,**fi},'forced_budget_refusal':exhausted},indent=2))
