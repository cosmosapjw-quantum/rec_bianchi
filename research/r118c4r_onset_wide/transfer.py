"""Finite-amplitude transfer of the same onset source across two receiving cells."""
from pathlib import Path
import numpy as np,json,hashlib
D=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
a=json.loads((D/'ONSET.json').read_text());by={(r['p'],r['step']):r for r in a['rows']};rows=[]
# This calibration is a measured finite pre-crossing slope, not an analytic tangent.
cal=[by[p,100]['counterfactual_dx_per_abs_p'] for p in [-1e-5,-2e-5,-2.7e-5]]
slope=float(np.median(cal))
for p in sorted(set(r['p'] for r in a['rows'] if r['p']<0)):
 x=by[p,99];y=by[p,100];pred=[x['counterfactual_dx_per_abs_p'],y['counterfactual_dx_per_abs_p']-slope];actual=[x['increment_gap'],y['increment_gap']]
 rows.append(dict(p=p,crossed=x['arrivals'][0]['arrival_minus_right']<0,arrival_minus_right=x['arrivals'][0]['arrival_minus_right'],counterfactual_departure=pred,observed_increment_gap=actual,unexplained=[a-b for a,b in zip(actual,pred)],two_cell_observed_sum=sum(actual),two_cell_prediction_sum=sum(pred)))
out=dict(calibration_p=[-1e-5,-2e-5,-2.7e-5],calibration_values=cal,pre_crossing_slope=slope,rows=rows,source_sha=sha(D/'ONSET.json'),scope='local finite-amplitude source timing transfer in steps 99 and 100, source-knot onset part only; step100 subtracts measured pre-crossing slope; not a full history or exact analytic derivative proof')
(D/'TRANSFER.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n')
print(json.dumps(out,indent=2))
