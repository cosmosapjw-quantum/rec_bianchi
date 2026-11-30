from pathlib import Path
import subprocess as sp,os,time,hashlib,sys,concurrent.futures,json
D=Path(__file__).resolve().parent;env=os.environ|dict(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
def run(a,log,cap):
 t=time.monotonic()
 with log.open('w') as f:
  try:rc=sp.run(a,env=env,stdout=f,stderr=sp.STDOUT,timeout=cap).returncode
  except sp.TimeoutExpired:rc=124
 return dict(command=a,exit=rc,seconds=time.monotonic()-t,log_sha=hashlib.sha256(log.read_bytes()).hexdigest())
def main():
 assert run([sys.executable,str(D/'test_cross.py')],D/'TEST.log',30)['exit']==0
 def go(lane):
  z=run([sys.executable,str(D/'cross_measure.py'),lane],D/f'CROSS_{lane}.log',1000);z.update(lane=lane);print(z,flush=True);return z
 with concurrent.futures.ThreadPoolExecutor(2) as ex:rows=list(ex.map(go,['coarse','fine']))
 (D/'RUNS.json').write_text(json.dumps(rows,indent=2)+'\n');assert all(x['exit']==0 for x in rows)
if __name__=='__main__':main()
