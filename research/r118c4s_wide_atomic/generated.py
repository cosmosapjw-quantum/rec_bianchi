def populate_wide(
    source: HMLAFlrwSource, *, z:float,
    xHII:float, xe:float,Tm_K:float,
    incoming_virtual, incoming_lyman, Q,
) -> OriginalFullAtomicSnapshot:
    """Original C populateTS_2photon including real/virtual/diffusion.

    The original quiescent q=0 Hubble and baryon density are used with the
    *same native source rates* as PR #91. The two-photon table has the same
    source archive SHA-256, normalized A2s value, and physical bin ordering.
    """
    incoming=_readonly(incoming_virtual,(NVIRT,),"fplus_virtual")
    ly=_readonly(incoming_lyman,(2,),"fplus_lyman")
    if not all(map(math.isfinite,(z,xHII,xe,Tm_K))):
        raise ValueError("nonfinite physical input")
    if not (z>=0 and 0<=xHII<1 and xe>=xHII and xe<=1+2*source.f_he
            and Tm_K>0 and Tm_K<=source.tcmb0_K*(1+z)*(1+1e-12)):
        raise ValueError("invalid physical xHII/xe/Tm input")
    H,nH_m3=source.cosmology(z)
    nH=nH_m3*1e-6
    Tr=KB_NATIVE_EV_K*source.tcmb0_K*(1+z)
    Tm=KB_NATIVE_EV_K*Tm_K
    x1s=1-xHII
    rate=source.table.evaluate(
        radiation_temperature_eV_rescaled=Tr,
        matter_to_radiation_temperature_ratio=Tm/Tr,
    )
    table=_canonical_twophoton_table(Path(source.table.archive_path))
    energy=table.energy_eV
    if not np.array_equal(rate.A1s_s_inv,table.A1s_s_inv):
        raise ValueError("atomic and photon source tables do not share identity")
    coupling=table.evaluate_canonical_coupling(radiation_temperature_eV=Tr)
    # C uses Tvr=-real->virtual, Trv=-virtual->real.
    Tvr=-np.array(coupling.real_to_virtual_s_inv,copy=True)
    Trv=-np.array(coupling.virtual_to_real_s_inv,copy=True)
    # The source's 80-bin tridiagonal diffusion rates are already available
    # from REC's independently ported original-C function.
    tab=np.column_stack((energy,table.integrated_rates_s_inv.T))
    vi=np.r_[np.arange(40),np.arange(41,81)]
    qvv=Q[np.ix_(vi,vi)].copy()
    out=-np.diag(qvv).copy()
    np.fill_diagonal(qvv,0.)
    off=np.zeros((311,311));off[100:180,100:180]=-qvv
    qc=np.zeros(311);qv=np.zeros(311)
    qc[100:180]=Q[40,vi];qv[100:180]=Q[vi,40]
    diff_out=np.zeros(311);diff_out[100:180]=out
    ly_rate=LYA_FACT_CM3*H/(nH*x1s)
    beta=rate.beta_s_inv
    alpha=rate.alpha_m3_s*1e6
    dalpha=rate.delta_alpha_m3_s*1e6
    saha=(SAHA_COEFFICIENT_CGS*Tr*math.sqrt(Tr)
          *math.exp(-IONIZATION_ENERGY_EV/Tr)/nH)
    dxe2=xe*xHII-saha*x1s
    R=rate.R_2p2s_s_inv
    lyb=math.exp(-E32_EV/Tr)
    lyg=math.exp(-E42_EV/Tr)
    rr=np.array([
        [beta[0]+3*R+3*ly_rate*(1.664786871919931*lyb+1.953125*lyg),
         -R],
        [-3*R,beta[1]+R+ly_rate],
    ],dtype=float)
    # Original C adds the sum of -Tvr *before* line-centre diffusion rates.
    rr[0,0]-=float(np.sum(Tvr[0]))
    rr[1,1]-=float(np.sum(Tvr[1]))
    rr[1,1]+=-Q[40,40]
    sr=np.array([
        nH*(saha*x1s*dalpha[0]+alpha[0]*dxe2)
        +3*ly_rate*x1s*1.664786871919931*ly[1],
        nH*(saha*x1s*dalpha[1]+alpha[1]*dxe2)
        +3*ly_rate*x1s*ly[0],
    ],dtype=float)
    # Source C calculates Gamma and Delta_tau BEFORE adjusting the
    # neighboring Ly-alpha 2p/virtual couplings below.
    gamma=-(Trv[0]+Trv[1])+diff_out
    tau=(gamma*x1s*(HPC_EV_CM/energy)**3*nH/(8*math.pi*H))
    p_survive,_=_original_escape_factors(tau)
    vv=np.zeros((3,NVIRT),dtype=float)
    vv[0]=np.where(
        tau>0,gamma/np.maximum(p_survive,np.finfo(float).tiny),
        2/(x1s*(HPC_EV_CM/energy)**3*nH/(8*math.pi*H)),
    )
    Tvr[1]-=qv
    Trv[1]-=qc
    sv=vv[0]*x1s*incoming*(1-p_survive)
    return off, OriginalFullAtomicSnapshot(
        Trr=rr,Trv=Trv,Tvr=Tvr,Tvv=vv,sr=sr,sv=sv,Dtau=tau,
        Alpha_cgs=alpha,DAlpha_cgs=dalpha,Beta_s_inv=beta,
        incoming_virtual=incoming,incoming_lyman=ly,
        nH_cgs=nH,H_s_inv=H,xHII=xHII,xe=xe,Tm_eV=Tm,
        Tr_eV=Tr,saha_ratio=saha,
    )
