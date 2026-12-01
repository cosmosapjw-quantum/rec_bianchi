import numpy as np
def implicit(J,r):
    return np.linalg.solve(np.asarray(J,float),-np.asarray(r,float))
