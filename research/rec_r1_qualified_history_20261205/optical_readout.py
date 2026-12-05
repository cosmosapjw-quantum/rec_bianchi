"""Positive optical readout for a finite stock interpolated in its original coordinate.

weight = c sigma_T n_H D |dt_n/ds| in the supplied monotone coordinate s.
A numeric weight declares an exactly constant measure density. A callback supplies
a nonnegative varying density. The refinement indicator assumes a smooth cell.
Split physical interfaces before calling. This is a postprocessor.
"""
from math import isfinite, fsum

def optical_depth(knots, weight, atol=1e-10, evaluations=1000000):
    if not isfinite(atol) or atol <= 0 or evaluations < 1 or len(knots) < 2:
        raise ValueError("positive tolerance, evaluation budget and two knots required")
    for s, x in knots:
        if not (isfinite(s) and isfinite(x) and x >= 0):
            raise ValueError("finite coordinate and nonnegative finite stock required")
    if any(a[0] >= b[0] for a,b in zip(knots,knots[1:])):
        raise ValueError("knots must increase in the original interpolation coordinate")
    cells = list(zip(knots, knots[1:]))
    if not callable(weight):
        if not isfinite(weight) or weight < 0:
            raise ValueError("invalid declared constant measure")
        tau = fsum((b-a)*weight*(0.5*x+0.5*y) for (a,x),(b,y) in cells)
        if not isfinite(tau):
            raise ArithmeticError("nonfinite optical depth")
        return tau, {"method":"exact_affine_stock","evaluations":0,"subdivisions":0}
    used = 0
    splits = 0
    terms = []
    indicators = []
    lo = knots[0][0]
    span = knots[-1][0] - lo
    for (a,x),(b,y) in cells:
        def sample(s):
            nonlocal used
            used += 1
            if used > evaluations:
                raise RuntimeError("optical quadrature evaluation budget exhausted")
            w = weight(s)
            if not isfinite(w) or w < 0:
                raise ValueError("nonnegative finite physical weight required")
            t = (s-a)/(b-a)
            value = w*((1-t)*x+t*y)
            if not isfinite(value):
                raise ArithmeticError("nonfinite optical integrand")
            return value
        m = 0.5*a + 0.5*b
        pending = [(a,b,sample(a),sample(m),sample(b),atol*((b-a)/span))]
        while pending:
            l,r,fl,fm,fr,tol = pending.pop()
            m = 0.5*l + 0.5*r
            lm,rm = 0.5*l + 0.5*m, 0.5*m + 0.5*r
            if not l < lm < m < rm < r:
                raise ArithmeticError("coordinate refinement reached floating-point resolution")
            f1,f3 = sample(lm), sample(rm)
            coarse = (r-l)*(fl+4*fm+fr)/6
            fine = (r-l)*(fl+4*f1+2*fm+4*f3+fr)/12
            if not isfinite(fine) or not isfinite(coarse):
                raise ArithmeticError("nonfinite optical quadrature sum")
            indicator = abs(fine-coarse)/15
            if indicator <= tol:
                terms.append(fine)
                indicators.append(indicator)
            else:
                splits += 1
                pending.extend([(m,r,fm,f3,fr,tol/2),(l,m,fl,f1,fm,tol/2)])
    return fsum(terms), {"method":"positive_refined_simpson","evaluations":used,
        "subdivisions":splits,"summed_asymptotic_indicator":fsum(indicators)}
