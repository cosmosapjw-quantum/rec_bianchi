from pathlib import Path
import subprocess as sp,sys,json,time,os,hashlib
from concurrent.futures import ThreadPoolExecutor
D=Path(__file__).resolve().parent
jobs=[('cut',2,1773,'kinetic_recoil',1),('cut',4,1773,'kinetic_recoil',1),('cut',2,1773,'kinetic_zero',1),('cut',4,1773,'fixed',1),('retain',4,1773,'fixed',1),('cut',4,256,'kinetic_recoil',2)]
def one(v):
 mode,n,N,kind,sub=v;name=f'{mode}_{n}_{N}_{kind}_s{sub}';cmd=[sys.executable,str(D/'coupled_thermal.py'),mode,str(n),str(N),kind,str(sub)];start=time.monotonic();env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
 with (D/(name+'.log')).open('w') as f:r=sp.run(cmd,stdout=f,stderr=sp.STDOUT,env=env)
 out=D/(name+'.json');data=json.loads(out.read_text()) if out.exists() else {};record=dict(name=name,command=cmd,exit_code=r.returncode,seconds=time.monotonic()-start,status=data.get('status','MISSING_RESULT'),steps=data.get('steps'),code_sha=hashlib.sha256((D/'coupled_thermal.py').read_bytes()).hexdigest())
 (D/(name+'_EXEC.json')).write_text(json.dumps(record,indent=2)+'\n');print(json.dumps(record),flush=True);return record
if __name__=='__main__':
 with ThreadPoolExecutor(max_workers=2) as pool:rows=list(pool.map(one,jobs))
 (D/'SUITE.json').write_text(json.dumps(rows,indent=2)+'\n')
