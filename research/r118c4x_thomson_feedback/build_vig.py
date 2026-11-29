from pathlib import Path
import subprocess as sp,hashlib,json,shutil,os,gzip
D=Path(__file__).resolve().parent;V=Path.home()/'vigilode';pin='ea7b910f86226bea2b09e2e8713d110590f9a6c6';C=D/'vig_bridge';C.mkdir(exist_ok=True);src=C/'src';src.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for name in ['directed','damped_moments']:
 p='crates/rodas5p-core/src/'+name+'.rs';raw=sp.check_output(['git','-C',str(V),'show',pin+':'+p]);(src/(name+'.rs')).write_bytes(raw)
(C/'LICENSE').write_bytes(sp.check_output(['git','-C',str(V),'show',pin+':LICENSE']))
(src/'lib.rs').write_bytes((D/'vig_bridge.rs').read_bytes())
(C/'Cargo.toml').write_text('[package]\nname="c4x-vig-probe"\nversion="0.1.0"\nedition="2021"\n[lib]\ncrate-type=["cdylib"]\n[dependencies]\nserde={version="1.0.229",features=["derive"]}\nthiserror="2.0.19"\n')
target=Path.home()/'r118c4x_vig_target';env=os.environ.copy();env.update(CARGO_BUILD_JOBS='2',CARGO_TARGET_DIR=str(target))
cmd=['cargo','build','--offline','--release','--manifest-path',str(C/'Cargo.toml')]
with (D/'VIG_BUILD.log').open('w') as f:rc=sp.run(cmd,env=env,stdout=f,stderr=sp.STDOUT,timeout=180).returncode
assert rc==0,rc
lib=target/'release/libc4x_vig_probe.so';(D/'libvig.so.gz').write_bytes(gzip.compress(lib.read_bytes(),mtime=0))
(D/'VIG_ID.json').write_text(json.dumps(dict(commit=pin,source={str(p.relative_to(D)):sha(p) for p in C.rglob('*') if p.is_file()},binary_sha=sha(lib),cmd=cmd,exit=rc,target=str(target)),indent=2)+'\n')
print('VIG_BRIDGE_OK',sha(lib),flush=True)
