from pathlib import Path
import hashlib,json
D=Path(__file__).resolve().parent;p=D/'center_diag.py';s=p.read_text();edits=[]
def edit(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b);edits.append(dict(old=a,new=b))
edit('A[1,1]-=Lya;rhs[1]-=3*Lya*x1*ly[:,0]','A[1,1]-=Lya;rhs[1]=ms*s.sr[1];ld=np.longdouble;center_row=A[1].astype(ld)')
edit(' F0=np.r_[phys(Z0)[I,0],rhs[1,0]-A[1]@Z0[:,0]]/s.H_s_inv;F1=np.vstack([phys(Z1)[I],-A[1]@Z1])*ms[0]/s.H_s_inv',' F0=np.r_[phys(Z0)[I,0],float(ld(rhs[1,0])-center_row@Z0[:,0].astype(ld))]/s.H_s_inv;F1=np.vstack([phys(Z1)[I],np.asarray(-center_row@Z1.astype(ld),float)])*ms[0]/s.H_s_inv')
edit('src=np.r_[phys(z)[I,0],rhs[1,0]-A[1]@z[:,0]]/s.H_s_inv','src=np.r_[phys(z)[I,0],float(ld(rhs[1,0])-center_row@z[:,0].astype(ld))]/s.H_s_inv')
edit('  csource=(ms[0]*s.sr[1]-(s.Trr[1]@r[:,0]+s.Trv[1]@v[:,0]-Lya*r[1,0]))/s.H_s_inv\n  assert cgap<1e-12 and abs(csource-src[8])<=1e-10*max(abs(csource),abs(src[8]),1e-300)\n  return o,float(gas[0]),err,src,r[:,0],v[:,0],cgap','''  terms=np.r_[ld(ms[0])*ld(s.sr[1]),-s.Trr[1].astype(ld)*r[:,0].astype(ld),-s.Trv[1].astype(ld)*v[:,0].astype(ld),ld(Lya)*ld(r[1,0])]
  csource=float(terms.sum(dtype=ld)/ld(s.H_s_inv));gross=float(np.sum(abs(terms),dtype=ld)/ld(s.H_s_inv))
  cerror=abs(csource-src[8])/max(gross,1e-300);neterr=abs(csource-src[8])/max(abs(csource),abs(src[8]),1e-300)
  assert cgap<1e-12 and cerror<5e-15,('center_constraint_or_gross',cgap,cerror,neterr)
  return o,float(gas[0]),err,src,r[:,0],v[:,0],cgap,cerror,neterr''')
edit('centre=0.;materr=0.;cg=0.;','centre=0.;materr=0.;cg=0.;cegross=0.;cenet=0.;')
edit('o,gf0,err,fout,rv,vv,cgap=fin(f);O+=o;gf+=gf0;materr=max(materr,err);fs+=fout;centre+=rv[1];cg=max(cg,cgap)','o,gf0,err,fout,rv,vv,cgap,cerror,neterr=fin(f);O+=o;gf+=gf0;materr=max(materr,err);fs+=fout;centre+=rv[1];cg=max(cg,cgap);cegross=max(cegross,cerror);cenet=max(cenet,neterr)')
edit('dt*F[8]*h*nu_c/e])','dt*F[8]*h*nu_c/e,cegross,cenet])')
edit('hat_energy_max=float(crr[:,5].max()))','hat_energy_max=float(crr[:,5].max()),center_source_gross_max=float(crr[:,8].max()),center_source_net_max=float(crr[:,9].max()))')
(D/'center.py').write_text(s)
(D/'REPAIR.json').write_text(json.dumps(dict(source_sha=hashlib.sha256(p.read_bytes()).hexdigest(),result_sha=hashlib.sha256((D/'center.py').read_bytes()).hexdigest(),edits=edits,scope='preserve old net-relative diagnostic failure; construct retained RHS without add-subtract; extended-precision centre residual with independent term-level gross scale'),indent=2)+'\n')
