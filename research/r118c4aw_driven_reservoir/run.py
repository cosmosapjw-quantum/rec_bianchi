from pathlib import Path
import subprocess as sp,sys,os,json,time,hashlib,concurrent.futures as cf
D=Path(__file__).resolve().parent;env=os.environ|{'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1'}
def run(lane):
 p=D/(lane.upper()+'.log');t=time.monotonic()
 with p.open('w') as f:
  try:r=sp.run([sys.executable,str(D/'campaign.py'),lane],env=env,stdout=f,stderr=sp.STDOUT,timeout=240).returncode
  except sp.TimeoutExpired:r=124
 row=dict(label=lane,command=[sys.executable,str(D/'campaign.py'),lane],exit=r,seconds=time.monotonic()-t,sha=hashlib.sha256(p.read_bytes()).hexdigest())
 with (D/'CAMPAIGN.jsonl').open('a') as f:f.write(json.dumps(row)+'\n')
 print(row,flush=True);assert r==0,lane
if __name__=='__main__':
 with cf.ThreadPoolExecutor(2) as ex:list(ex.map(run,['dynamic','frozen']))
