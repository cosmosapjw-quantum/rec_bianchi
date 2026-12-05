"""Independent composite Simpson check in u=ln(1+z) on the same redshift-linear stock."""
import json, math, csv, sys
with open(sys.argv[1]) as f:
    history=sorted((float(r['z']),float(r['xe'])) for r in csv.DictReader(f) if 950<=float(r['z'])<=1250)
def readout(n):
    terms=[]
    for (zl,xl),(zr,xr) in zip(history,history[1:]):
        ul,ur=math.log1p(zl),math.log1p(zr)
        du=(ur-ul)/n
        for k in range(n+1):
            z=math.expm1(ul+k*du)
            a=1+z
            x=xl+(xr-xl)*(z-zl)/(zr-zl)
            rad=4.48162687719e-7*2.7255**4*(1+0.227107317660239*3.03821934419124)
            h=3.2407792896393e-18*math.sqrt(0.14309694000000003*a**3+rad*a**4+0.31113726660800006)
            n_h=11.223846333047*0.0224*(1-0.2454)*a**3
            w=1 if k in (0,n) else (4 if k%2 else 2)
            # dt_n=du/H (integrating the reversed path here).
            terms.append(w*du/3 *299792458. *6.6524587321e-29*n_h*x/h)
    return math.fsum(terms)
out={str(n):readout(n) for n in (4,8,16)}
assert len(history)==301 and abs(out['16']-4.7679723535673535)<2e-13
print(json.dumps(out,indent=2))
