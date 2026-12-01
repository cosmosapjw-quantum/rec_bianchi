from pathlib import Path
import subprocess as sp,sys,os,json,hashlib,time,concurrent.futures as cf
D=Path(__file__).resolve().parent;repo=D.parents[1];env=os.environ|{'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','CARGO_BUILD_JOBS':'2'}
def run(cmd,label,cap,cwd=D):
 p=D/(label+'.log');start=time.monotonic()
 with p.open('w') as f:
  try:rc=sp.run(cmd,env=env,stdout=f,stderr=sp.STDOUT,timeout=cap,cwd=cwd).returncode
  except sp.TimeoutExpired:rc=124
 row=dict(label=label,command=cmd,cwd=str(cwd),exit=rc,wall_seconds=time.monotonic()-start,sha=hashlib.sha256(p.read_bytes()).hexdigest())
 with (D/'CAMPAIGN.jsonl').open('a') as f:f.write(json.dumps(row)+'\n')
 print(row,flush=True);assert rc==0,label
def main():
 with cf.ThreadPoolExecutor(3) as ex:
  jobs=[ex.submit(run,[sys.executable,str(D/'history_kernel.py'),str(i)],f'KNOT_{i}',900) for i in [32,96]]
  jobs.append(ex.submit(run,['cargo','run','--release','--locked','--example','r118c4au_saha_clock'],'SAHA_CLOCK',120,repo/'rust/rec_microphysics'))
  for f in jobs:f.result()
 run([sys.executable,str(D/'study.py')],'STUDY',240)
 run(['cargo','test','--release','--locked','--test','r153_saha','--test','r118c4at_saha_response'],'SAHA_TEST',120,repo/'rust/rec_microphysics')
if __name__=='__main__':main()
