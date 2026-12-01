import numpy as np
def schur(y0,yn,rhs,den):
    if not np.isfinite(den) or abs(den)<1e-10:raise ValueError('singular gas Schur')
    x=rhs/den
    return y0+yn*x,x
def active_jac(C,low_eval,dscale,eps):
    J=np.zeros((7,3));J[:3]=C;J[4]=(-low_eval+eps*dscale)@C
    return J
