import sys,json,hashlib
from pathlib import Path
import numpy as np
W=Path(__file__).resolve().parents[2];Q=Path(__file__).parent
R=Path.home()/'Downloads/htt_r109_original_rec'
sys.path[:0]=[str(W/'research/r118c4bd_two_lane_20261202'),str(R/'research/rec_causal_preparation_20261201'),str(R/'research/r118c4ba_coupled_history'),str(R/'src')]
from clock_probe import bind,m
from weak_math import event_map,weak_forward
p=m.HotProblem(None,True);bind(p,.034,1134,16)
raw=Path.home()/'research_cycle_backups/brr_c4bd_20261202/rec/native_raw/native_0.034.npz'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(raw)=='b302682cc8202960392b06fc22ff51cad2a7fbf68226c7b561c0eddef4c3b246'
z=np.load(raw);he=z['clock'];A=z['history'];assert np.array_equal(p.he,he)
path=W/'rust/rec_microphysics/data/rec_autonomous/memory.bin'
with path.open('wb') as f:
 def put(a):f.write(np.asarray(a,dtype='<f8').tobytes())
 put([2])
 for i in [1135,1150]:
  ev=event_map(p.m,he,i,0);ii,rr,cc,ww,splits=ev
  actual=A[ii,rr,p.ctx.src[cc]]
  expect=weak_forward(A,ev,p.ctx.src)
  put([i,len(ii),he[i-1],he[i]])
  data=np.c_[ii,rr,cc,he[ii],he[ii+1],actual,ww.reshape(-1,35)]
  put(data);put(expect)
  print('actual event blocks',i,len(ii),'split',splits,'input max',np.max(np.abs(actual)),flush=True)
j=json.loads((Q/'INPUTS.json').read_text())
j['source'][str(R/'research/r118c4ba_coupled_history/weak_math.py')]=sha(R/'research/r118c4ba_coupled_history/weak_math.py')
j['generated'].append(dict(file=path.name,sha256=sha(path),bytes=path.stat().st_size))
(Q/'INPUTS.json').write_text(json.dumps(j,indent=2)+'\n')
