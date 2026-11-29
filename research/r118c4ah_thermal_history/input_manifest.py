from pathlib import Path
import subprocess as sp,json,hashlib,sys
D=Path(__file__).resolve().parent;R=D.parents[1];B=Path('/home/cosmosapjw/worktrees/bass-r109-native-20261124');recsha='e56d189d83fd133b31cbe848abdf9d4b0d4ab9a6';basssha='013bec6ae8ed94ba4176661ffe514508ab2b5130'
sys.path.insert(0,str(D));import coupled_thermal as m
files=[R/'research/r118c4ab_owner_decomposition/OWNERS.npz',m.Y/'physical_updated.npz',m.Y/'PHYSICAL2.npz',m.Y/'physical_updated.json',m.Y/'absolute_updated.py',R/'research/r118c4s_wide_atomic/generated.py',B/'research/r118c4aa_calibrated_source/SOURCE_BINDING.json',m.P/'POSITIVE.npz',m.NLP/'EVENT_GRAPH.npz']
st=json.loads(files[6].read_text())['states'];files.extend(m.W/v['name']/'WEAK.npz' for v in st[1:]);archive=Path(m.m0.context(128).model.table.archive_path);files.append(archive)
for mod in list(sys.modules.values()):
 p=getattr(mod,'__file__',None)
 if p and str(p).startswith(str(R)) and Path(p).suffix=='.py' and not str(p).startswith(str(D)):files.append(Path(p))
rows=[]
for p in sorted(set(files)):
 raw=p.read_bytes();h=hashlib.sha256(raw).hexdigest();root=B if p.is_relative_to(B) else R if p.is_relative_to(R) else None;rev=basssha if root==B else recsha;ref=None
 if root:
  q=sp.run(['git','-C',str(root),'show',rev+':'+str(p.relative_to(root))],capture_output=True)
  if q.returncode==0:ref=hashlib.sha256(q.stdout).hexdigest();assert ref==h,(p,h,ref)
 rows.append(dict(path=str(p),bytes=len(raw),sha256=h,mtime_ns=p.stat().st_mtime_ns,baseline_commit=rev if ref else None,baseline_git_sha256=ref))
out=dict(files=rows,binding='current actual inputs checked against pinned original commits where tracked; run outputs separately bind their directly loaded history/geometry/event/operator hashes; not an unobserved before/after claim',rec_baseline=recsha,bass_baseline=basssha)
(D/'INPUT_MANIFEST.json').write_text(json.dumps(out,indent=2)+'\n');print('bound',len(rows),'files',sum(r['bytes'] for r in rows),'bytes')
