from pathlib import Path
import subprocess as sp,os,time,hashlib,sys,concurrent.futures,json
D=Path(__file__).resolve().parent;env=os.environ|dict(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
def main():
 def run(item):
  kind,n,N=item;name=f'{kind}_{n}_{N}';args=[sys.executable,str(D/'center.py'),'center_match_geo',str(n),str(N),'fixed','1',kind];st=time.monotonic()
  log=D/(name+'.log')
  with log.open('w') as f:
   try:rc=sp.run(args,env=env,stdout=f,stderr=sp.STDOUT,timeout=1100).returncode
   except sp.TimeoutExpired:rc=124
  x=dict(kind=kind,n=n,N=N,command=args,exit=rc,seconds=time.monotonic()-st,log_sha=hashlib.sha256(log.read_bytes()).hexdigest());print(x,flush=True);return x
 # Test the exact physical prefix first, then all three whole owner histories.
 with concurrent.futures.ThreadPoolExecutor(3) as ex:rows=list(ex.map(run,[('event',8,16),('event_joint',8,16),('event_joint',16,16)]))
 (D/'SMOKE.json').write_text(json.dumps(rows,indent=2)+'\n')
 for r in rows:
  p=D/f"center_match_geo_{r['kind']}_{r['n']}_{r['N']}_fixed_s1.json"
  if r['exit'] or not p.exists() or json.loads(p.read_text())['status']!='COMPLETE':return
 with concurrent.futures.ThreadPoolExecutor(3) as ex:rows=list(ex.map(run,[('event',8,1773),('event_joint',8,1773),('event_joint',16,1773)]))
 (D/'RUNS.json').write_text(json.dumps(rows,indent=2)+'\n')
if __name__=='__main__':main()
