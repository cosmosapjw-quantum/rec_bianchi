from pathlib import Path
import subprocess as sp,os,time,hashlib,sys,concurrent.futures,json
D=Path(__file__).resolve().parent
env=os.environ|dict(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
def main():
 def run(item):
  m,s=item;name=f'{m}_s{s}';args=[sys.executable,str(D/'center.py'),'center_match_'+m,'8','128','fixed',str(s)];st=time.monotonic()
  log=D/(name+'.log')
  with log.open('w') as f:
   try:rc=sp.run(args,env=env,stdout=f,stderr=sp.STDOUT,timeout=900).returncode
   except sp.TimeoutExpired:rc=124
  x=dict(mode=m,substeps=s,command=args,exit=rc,seconds=time.monotonic()-st,log_sha=hashlib.sha256(log.read_bytes()).hexdigest());print(x,flush=True);return x
 with concurrent.futures.ThreadPoolExecutor(2) as ex:rows=list(ex.map(run,[(m,s) for s in [1,2] for m in ['cut','half','outer']]+[('half',4)]))
 (D/'RUNS.json').write_text(json.dumps(rows,indent=2)+'\n')
if __name__=='__main__':main()
