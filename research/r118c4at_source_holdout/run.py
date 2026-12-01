"""Bounded reproducible C4AT numerical campaign; all outputs remain in this scope."""
from pathlib import Path
import os,sys,json,subprocess,time,datetime,hashlib,concurrent.futures
D=Path(__file__).resolve().parent;R=D.parent.parent
ENV=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def run(name,argv,cap,cwd=D):
 t=time.monotonic();start=now();rc=None;error=None
 with (D/(name+'.log')).open('w') as log:
  try:rc=subprocess.run(argv,cwd=cwd,env=ENV,stdout=log,stderr=subprocess.STDOUT,timeout=cap).returncode
  except subprocess.TimeoutExpired:rc=124;error='wall cap exceeded'
 out=dict(name=name,argv=list(map(str,argv)),cwd=str(cwd),started_utc=start,finished_utc=now(),wall_seconds=time.monotonic()-t,wall_cap_seconds=cap,returncode=rc,error=error,log_sha=sha(D/(name+'.log')))
 (D/(name+'_RUN.json')).write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out),flush=True);return out

def main():
 frozen=sha(D/'FROZEN_TRAINING.json');inputs=json.loads((D/'BASELINE.json').read_text())['source_hashes'];assert all(sha(R/p)==v for p,v in inputs.items() if not p.endswith('src/saha.rs'))
 capture=run('CAPTURE',[sys.executable,str(D/'capture.py')],1200);assert capture['returncode']==0,capture
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:knots=list(ex.map(lambda i:run(f'KNOT_{i}',[sys.executable,str(D/'history_kernel.py'),str(i)],900),[1,64,128]))
 assert all(v['returncode']==0 for v in knots),knots
 hold=run('HOLDOUT',[sys.executable,str(D/'holdout.py')],180);assert hold['returncode']==0,hold
 native=run('NATIVE_TEST',['cargo','test','--release','--locked','--test','r153_saha','--test','r118c4at_saha_response'],180,R/'rust/rec_microphysics');assert native['returncode']==0,native
 with (D/'SAHA_RESPONSE.json').open('w') as output,(D/'SAHA_BUILD.log').open('w') as err:
  q=subprocess.run(['cargo','run','--release','--locked','--example','saha_response'],cwd=R/'rust/rec_microphysics',env=ENV,stdout=output,stderr=err,timeout=180)
 assert q.returncode==0;json.loads((D/'SAHA_RESPONSE.json').read_text())
 assert sha(D/'FROZEN_TRAINING.json')==frozen
 result=dict(status='completed',capture=capture,kernels=knots,holdout=hold,native=native,saha_example_exit=q.returncode,frozen_training_sha=frozen,original_inputs_unchanged={p:sha(R/p)==v for p,v in inputs.items() if not p.endswith('src/saha.rs')},current_saha_sha=sha(R/'rust/rec_microphysics/src/saha.rs'),code_sha={p.name:sha(p) for p in D.glob('*.py')},result_sha=sha(D/'RESULT.json'),saha_sha=sha(D/'SAHA_RESPONSE.json'))
 (D/'RUN.json').write_text(json.dumps(result,indent=2)+'\n');print('COMPLETE',flush=True)
if __name__=='__main__':main()
