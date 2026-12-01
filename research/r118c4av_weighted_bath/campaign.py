from pathlib import Path
import subprocess as sp,sys,os,json,time,hashlib,concurrent.futures as cf
D=Path(__file__).resolve().parent;env=os.environ|{'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1'}
def run(name,cmd,cap):
 p=D/(name+'.log');t=time.monotonic()
 with p.open('w') as f:
  try:r=sp.run(cmd,env=env,stdout=f,stderr=sp.STDOUT,timeout=cap).returncode
  except sp.TimeoutExpired:r=124
 row=dict(label=name,command=cmd,exit=r,seconds=time.monotonic()-t,sha=hashlib.sha256(p.read_bytes()).hexdigest())
 with (D/'CAMPAIGN.jsonl').open('a') as f:f.write(json.dumps(row)+'\n')
 print(row,flush=True);assert r==0,name
def main():
 run('CAPTURE',[sys.executable,str(D/'capture.py')],900)
 with cf.ThreadPoolExecutor(3) as ex:list(ex.map(lambda i:run(f'KNOT_{i}',[sys.executable,str(D/'history_kernel.py'),str(i)],600),[1,64,128]))
 with cf.ThreadPoolExecutor(2) as ex:list(ex.map(lambda n:run(n.upper(),[sys.executable,str(D/(n+'.py'))],180),['study','reservoir']))
if __name__=='__main__':main()
