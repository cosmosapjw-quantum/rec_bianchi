# REC.R1 and finite-history optical readout

The native selected tip is 5a9dc51fa18fd85c5642086262cd858ab4a57778 (tree 9dba23eb8c16676e06f491ab76fe42eda01935b8). Its science parent 72ff20db50548eb7b2717eecc57ab0bd220b98fc has tree c6397aa3a878236db5ab64899cce0c97cf789969. The unchanged original PR-05C2C1B2B1E1C owner swap has zero newly admitted original nodes. This branch takes REC.R1 only. The source of the history, the physical clock, and the interpolation rule determine the observable reconstructed from a table. An independent theory question asks how uncertainty in interpolation of x_e changes optical transmission under an arbitrary supplied expansion and ray history.

## R2 · trace equilibrium, supplied and evolved providers

Dossier XIV (tex blob a060b5b17be651927c0670f95f46049edea750bd) and the native plan distinguish the three providers. The default file exporter blob 12c7797f11b757e05ce7c5dfbdbdf5923c3154dc consumes supplied x_e=proper n_e/n_H and prepends an ideal Saha equilibrium control only when requested above its top. rec_owned_history (blob 67088c7f7a881e87dd8a7da543f7e3e789c513be) separately evolves reduced H/Tm on prescribed LRS-I with neutral He. The supplied 8001-row history has SHA256 c7c113af50fd49e7937a3bfef15ac2e295fe51cc161e83196bc921e0f02c98ce. Its provenance survives format changes. R160 f8edced996c12efa2084ba36af3b7858a038fdee changes the exporter alone relative to b4e5017f0700fab4682c903fec8dae453836f406.

## R3 · specify the photon worldline and chart domains

Use (-,+,+,+), SI proper densities, normal-observer path time t_n [s] and proper matter velocity relative to this observer. Along a specified null ray e set D=gamma(1-beta.e)>0 and b=c sigma_T n_H D [1/s] in the cold Thomson regime. Define tau=integral b x_e dt_n and transmission P=exp(-tau) for extinction of the incident ray. This is an optical readout, without in-scattering/emission, and requires an independently supplied trajectory b(t), not just x_e(z). The reference export chart uses a label z_a=a_ref/a-1 and N=ln[(1+z_emit)/(1+z_a)] on a monotone segment. The direction-dependent observed photon redshift in anisotropic transport requires separate data.

## R4 · derive coordinate covariance and select original knot representation

Use dN=H dt_n and dz_a=-(1+z_a)H dt_n with H=d ln a/dt_n. On expansion tau=integral_(N0)^N1 b x_e dN/H = integral_(z_end)^(z_emit) b x_e dz_a/[(1+z_a)H]. Across a change of sign use oriented branches or proper time. Reparametrizing the identical continuous interpolant preserves tau. Interpolating the same knots afresh in a nonlinear coordinate generally changes it. Keep the exact original z knots (and calculate N from them once) for the three-column export. Decoding a rounded logarithm for provider ownership at a sharp join can misclassify the join itself.

## R5 · bound optical impact of supplying an interpolated history

Suppose each original chart cell [z_i,z_(i+1)] has x_e twice continuously differentiable, both tabulated endpoints exact and |x_e''|<=M_i in that chart. Its chord L_i has x_e-L_i=x_e''(xi)(z-z_i)(z-z_(i+1))/2, hence |x_e-L_i|<=M_i h_i^2/8. Split any physical discontinuity or derivative break, including the Saha junction, before applying this bound. For B_i=integral_cell b dt_n, positivity gives |delta tau|<=sum_i B_i M_i h_i^2/8. If endpoint absolute errors are e_i, convex interpolation adds B_i max(e_i,e_(i+1)). Both taus are nonnegative, hence |delta P|<=exp(-min(tau,tau_tilde)) |delta tau| by the mean value theorem. Finite data alone do not identify M_i. These formulas separate source, interpolation and time quadrature errors.

## R6 · cross-check the propagation estimate by variation of constants

Independent route: dP/dt=-b x P. Subtract a second equation with the same b and initial P=1, and use the integrating factor to get P(T)-Ptilde(T)=-integral exp[-integral_t^T b x] b(t)(x-xtilde)(t)Ptilde(t)dt. With nonnegative absorption the factors lie in [0,1], giving the same unit-Lipschitz inequality |delta P|<=integral b |delta x| dt. Zero opacity and exact chord give zero error. Material proper-time scalar rates scale differently from ray extinction, so a universal 1/gamma substituted into b would already fail for parallel and opposite rays at fixed beta. All terms in tau, its estimate, and P are dimensionless.

## R7 · execute finite chart and convexity witnesses

The exact rational controls in the archived C10 theory_witness.py (active replay: rec_r1_replay controls) test a nonlinear chart z=2/(1+t)-1, t in [0,1], opacity=(1+t)^2 per unit test time. Both charts integrate to 7/3. A chord in t integrates to 5/2, giving error 1/6 below 1/4. With a dimensionless stock exactly affine in z, rebuilding the chord in t changes the midpoint (1/3 versus 1/2). Separate finite-precision witnesses demonstrate that temperature at the upper join must be selected using ownership recorded when building rows. See theory_witness.json for executed counts.

## R8 · admit conditional estimates and isolate the donor defect

The path-measure identity and conditional interpolation bound follow for the given nonnegative rate and finite smooth cells. Neither provides a global closure or a fitted cosmological rate. R160's unrestricted fallback to T_gamma if no Tm_K exists is unqualified for a supplied late-time history. Its inverse-log reclassification may switch thermal owner near the join. Port its CLI format but use original z knots/explicit prefix count and require positive finite supplied temperatures only in z mode; leave legacy two-column parsing alone. No floating comparison to reconstructed z selects a provider.

## R9 · map physical source and method selection to implementation

Contract: default eta and explicit eta reproduce the baseline stdout bytes with the supplied fixture and same flags. z outputs z, xe_per_H, T_b_K. Preserve exact supplied interior knots. Endpoints interpolated on z by the native scheme, Saha-owned prefix Tb=T0*(1+z) explicitly equilibrium control. This is a reference history tool. Independent native kinetic results use a different entry. Record H/He abundance conversion Y/[(1-Y)*3.97153] for default fHe or explicit number ratio for override. For the separate optical diagnostic adopt the VigilODE MethodAutoPolicy pattern (2b479928d24ef4cff9a3bb325191af7ab9140618 selection/frontend.rs): choose an exact cell calculation when supplied data are affine, or refine a positive quadrature with an explicit error/budget and fail on exhaustion for tabulated complex coefficients. Never switch the physical RHS or infer H from a Bianchi label.

## R10 · fix the coding start and evidence boundaries

C1 starts from a locked native test and baseline stdout capture on the tracked 8001-row table. C2-C6 qualify the R160 format and provider behavior with the current methods. C7-C9 verify the physical source at the junction, table identity, and a bounded independent adaptive optical diagnostic against an analytic witness. C10 records REC.R1 against its five native acceptance conditions, names the next ready native nodes REC.R2 (shared schema also needed) and REC.R3, and preserves the original macro's status. No TCA/FSA term or averaged Bianchi source enters this construction. The optical diagnostic does not advance a second DAG node.
