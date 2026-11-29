from pathlib import Path
import tempfile,shutil,numpy as np,json
import paired
D=Path(__file__).resolve().parent
with tempfile.TemporaryDirectory(prefix='c4u_control128_',dir=D) as tmp:
 paired.D=Path(tmp);paired.main(128)
 for f in ['PAIRED.json','PAIRED.npz','PREFIX.npz']:
  shutil.copyfile(Path(tmp)/f,D/('CONTROL128_'+f))
a=np.load(D/'CONTROL128_PAIRED.npz');b=np.load(D/'PAIRED.npz');assert np.array_equal(a['u'],b['u'][:129]) and np.array_equal(a['dy'],b['dy'][:129]);print('CONTROL128 prefix exact identity',flush=True)
