from pathlib import Path
D=Path(__file__).resolve().parent
s=(D/'coupled.py').read_text()
def edit(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
edit('interfaces=[];kinrows=[]','interfaces=[];pairchecks=[];kinrows=[]')
edit('blocks.append((fin,s,m0.mass[0,j],Q))','oc,sc=build(mask(Q,"cut"));blocks.append((fin,s,m0.mass[0,j],Q,off,oc,sc))')
edit('inter=np.zeros((2,3))','inter=np.zeros((2,3));pc=np.zeros((2,5));ownererr=0.')
edit('for fin,s,ms,Q in blocks:', 'for fin,s,ms,Q,off,oc,sc in blocks:')
edit('    for k0,M0 in enumerate([cen,ext]):','    enabled=np.zeros(8);enabled_gross=0.\n    for k0,M0 in enumerate([cen,ext]):')
edit('     inter[k0,0]+=cur[iv].sum();inter[k0,1]+=cur.sum()-cur[iv].sum();inter[k0,2]+=np.sum(abs(cur))','''     inter[k0,0]+=cur[iv].sum();inter[k0,1]+=cur.sum()-cur[iv].sum();inter[k0,2]+=np.sum(abs(cur))
     jj=np.setdiff1d(np.arange(81),iv);pairs=M0[np.ix_(iv,jj)]*vv0[jj][None,:]/s.H_s_inv-M0[np.ix_(jj,iv)].T*vv0[iv][:,None]/s.H_s_inv
     inn=np.array([math.fsum(row) for row in pairs]);out=np.array([-math.fsum(col) for col in pairs.T]);gr=math.fsum(abs(pairs).ravel());den=max(gr,1e-300)
     dep=P0@inn;pc[k0,0]=max(pc[k0,0],abs(math.fsum(inn)+math.fsum(out))/den)
     pc[k0,1]=max(pc[k0,1],float(np.sum(abs(inn-cur[iv]))/den))
     pc[k0,2]=max(pc[k0,2],abs(math.fsum(dep)-math.fsum(inn))/den)
     pc[k0,3]=max(pc[k0,3],abs(math.fsum((nu0+d*x)*dep)-math.fsum(nu[I]*inn))/(den*nu0))
     pc[k0,4]+=gr
     if mode=='retain' or (mode=='centre' and k0==0) or (mode=='outer' and k0==1):enabled+=inn;enabled_gross+=gr
    p0,_=m0.fs._original_escape_factors(s.Dtau);p1,_=m0.fs._original_escape_factors(sc.Dtau)
    difrow=(-(s.Tvr-sc.Tvr).T@rv-(off-oc)@vv-(p0*s.Tvv[0]-p1*sc.Tvv[0])*vv)[I]/s.H_s_inv
    ownererr=max(ownererr,float(np.sum(abs(difrow-enabled))/max(enabled_gross,1e-300)))''')
edit('inter,kin2*dt)','inter,kin2*dt,pc,ownererr)')
edit('th,inter,kin2=data','th,inter,kin2,pc,ownererr=data')
edit('interfaces.append(inter);kinrows.append(kin2)','interfaces.append(inter);pairchecks.append(np.r_[pc.ravel(),ownererr]);kinrows.append(kin2)')
edit("name=f'{mode}_{n}_{original_N}_{thermal}_s{substeps}'","name=f'probe_{mode}_{n}_{original_N}_{thermal}_s{substeps}'")
edit('interface=np.array(interfaces),kinetic=','interface=np.array(interfaces),paircheck=np.array(pairchecks),kinetic=')
(D/'interface_probe.py').write_text(s)
