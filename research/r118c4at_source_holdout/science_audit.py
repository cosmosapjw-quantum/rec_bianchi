"""Independent raw-data ownership, source-adjoint contraction and ledger audit."""
from pathlib import Path
import numpy as np,json,hashlib,math
D=Path(__file__).resolve().parent;R=D.parent.parent

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    run=json.loads((D/'RUN.json').read_text());result=json.loads((D/'RESULT.json').read_text());capture=json.loads((D/'CAPTURE.json').read_text());freeze=json.loads((D/'FROZEN_TRAINING.json').read_text());cap=np.load(D/'CAPTURE.npz');replay=np.load(D/'REPLAY.npz');original=np.load(D.parent/'r118c4al_geometric_owner/center_match_geo_event_joint_16_1773_fixed_s1.npz');raw=np.load(D/'HOLDOUT.npz');g=np.load(D.parent/'r118c4ao_event_nodes/GRAPH_fine.npz');m=int(g['inner_count']);ep=float(g['energy_offset_eV']);scale=float(g['scale']);x=g['x'][:m];y=g['x'][m:]
    assert run['status']=='completed' and all(run['original_inputs_unchanged'].values())
    assert run['result_sha']==sha(D/'RESULT.json') and result['raw_sha']==sha(D/'HOLDOUT.npz') and result['capture_sha']==sha(D/'CAPTURE.npz') and result['frozen_training_sha']==sha(D/'FROZEN_TRAINING.json')
    parity={k:(replay[k].dtype.str==original[k].dtype.str and replay[k].shape==original[k][:len(replay[k])].shape and replay[k].tobytes(order='C')==original[k][:len(replay[k])].tobytes(order='C')) for k in ['gas_x','gas_T','dy','ledger','source','center','u']};assert all(parity.values())
    assert cap['rays'].shape==(128,32,311) and np.array_equal(cap['clock'][:,0],original['u'][897:1025])
    assert np.all(cap['rays']>0) and np.all(cap['weights']>0) and max(abs(cap['weights'].sum(1)-1))<1e-14
    assert np.max(abs(np.einsum('tr,trf->tf',cap['weights'],cap['rays'])-cap['occupation']))<1e-20
    prior=D.parent/'r118c4as_retarded_source';train=json.loads((prior/'GOAL_SOURCE.json').read_text())
    assert freeze['training_goal_sha']==sha(prior/'GOAL_SOURCE.json') and freeze['training_history_sha']==sha(prior/'HISTORY.npz') and freeze['training_capture_sha']==sha(prior/'CAPTURE.npz')
    for count in [5,9,17,33]:assert freeze['schedules'][str(count)]['indices']==next(r for r in train['rows'] if r['count']==count and r['lane']=='goal_dp')['indices']
    # A direct edge-form check of the physical sign, number and recoil at first late snapshot.
    C=np.load(D/'KNOT_1.npz')['C'];a=raw['activity'];Pi=raw['Pi'];n0=raw['N0'];F=C*(a[0,m:][None,:]-a[0,:m,None]);dx=x[:,None]-y[None,:]
    b=C@a[0,m:]/scale;loss=C.sum(1)/Pi[0,:m];K=np.sum(dx*C,axis=1)/Pi[0,:m];q=np.sum(dx*C*a[0,m:][None,:])/scale
    fnode=b-loss*n0;Qnode=q-K@n0;Qedge=np.sum(dx*F)/scale;Ngross=np.sum(C*(abs(a[0,m:])[None,:]+abs(a[0,:m,None])))/scale;Egross=np.sum(abs(dx)*C*(abs(a[0,m:])[None,:]+abs(a[0,:m,None])))/scale
    ndef=abs(fnode.sum()-F.sum()/scale);edef=abs(Qnode-Qedge);assert ndef<1e-12*max(Ngross,1e-300) and edef<1e-12*max(Egross,1e-300)
    assert abs(np.sum(x[:,None]*F)-np.sum(y[None,:]*F)-np.sum(dx*F))<1e-12*max(Egross*scale,1e-300)
    ts=raw['time_s'];omega=raw['omega'];outer=a[:,m:];rows=[]
    for r in result['rows']:
        tag=f"{r['lane']}_{r['count']}";ids=raw[tag+'_ids'];assert ids.tolist()==r['indices'] and len(ids)==r['count'] and np.all(np.diff(ids)>0)
        A=np.column_stack([np.interp(ts,ts[ids],outer[ids,j]) for j in range(outer.shape[1])]);terms=np.sum(omega*(A-outer),axis=1);prediction=math.fsum(terms)*ep*scale
        assert abs(prediction-r['signed_error_eV_H'])<1e-18
        ledger=raw[tag+'_ledger'];number=float(np.max(abs(ledger[:,0]+ledger[:,2]-n0.sum())));energy=float(np.max(abs(ledger[:,1]+ledger[:,3]-x@n0-ledger[:,4])))
        assert number<1e-12 and energy<1e-11 and np.all(ledger[:,5]>0)
        assert abs(ledger[-1,4]*ep*scale-r['recoil_eV_H'])<1e-18
        rows.append(dict(lane=r['lane'],count=r['count'],adjoint_check_eV_H=float(prediction-r['signed_error_eV_H']),number_defect=number,energy_defect=energy))
    native=(D/'NATIVE_TEST.log').read_text();assert native.count('test result: ok. 4 passed; 0 failed')==2
    saha=json.loads((D/'SAHA_RESPONSE.json').read_text());assert len(saha['rows'])==7 and all(np.isfinite([v for k,v in row.items() if k!='z']).all() for row in saha['rows'])
    report=dict(status='finite_assertions_verified',byte_parity=parity,identity_definition='dtype.str, shape and C-order raw bytes equal',late_capture_shape=list(cap['rays'].shape),frozen_training_identity=True,source_edge_number_defect_scaled=float(ndef),source_edge_energy_defect_scaled=float(edef),source_edge_number_gross=float(Ngross),source_edge_energy_gross=float(Egross),contractions=rows,native_tests='8 passed;0 failed across2 targeted suites',saha_example_rows=7,scope='prescribed-bath late-window source error and equilibrium local partials; no return/thermal closure or global bound',hashes={f:sha(D/f) for f in ['RESULT.json','HOLDOUT.npz','CAPTURE.npz','REPLAY.npz','FROZEN_TRAINING.json','SAHA_RESPONSE.json','RUN.json']})
    (D/'SCIENCE_AUDIT.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
