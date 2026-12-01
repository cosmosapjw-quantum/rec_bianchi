import numpy as np
from thermal_math import thermal_balance
a=thermal_balance(.15,.14,1.,.99,1e-4,3001/3000,3000/3000,3000.5,1e-15,1e-9,0.,.08)
assert np.isfinite(a['Rtheta']) and abs(a['identity_defect'])<1e-13
assert a['lambda_dt']>0
print('thermal finite energy identity passed')
