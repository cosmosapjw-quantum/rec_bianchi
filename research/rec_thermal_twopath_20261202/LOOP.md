
## R1. Near-bath capture ownership and material-frame angular transport

Base 946199bfb2fbc536779f9a946d721757d87df6eb includes dde4aeba, the REC two-lane handoff. Divergent f8edced9 exports a BASS table. Original PR-05C2C1B2B1E1C remains partial. Test the next obligation from NEXT.md: at fixed bath compare resolved 20/32/40/48 H shells against original HyRec on its actual rate domain; separate atomic quadrature from shell truncation. Run a matched native live 561-node graph refinement. Additional pure theory: susceptibility of successful capture and mode loss across a sharp material-frame photoionization threshold. These are bounded local and trajectory statements. Prior worktree remained dirty and locked worktree retained.

## R2. Source equations and actual donor

Ali-Haimoud & Hirata, arXiv:1006.1355v2 pp.3,5, Eqs.(2),(17): effective capture equals direct plus interior capture times probability of reaching interface. With radiative interior transitions at fixed bath, these probabilities are independent of electron temperature. This makes a positive common measure possible. Original HyRec table (atom.bin, load and rate) gives successful capture in cm³/s. Its return field is explicitly zero in the implementation, hence cannot furnish an independent signed-return measurement. Microscopic Atom::rates gives SI m³/s and energy rate eV m³/s. For the distinct angular problem consume the existing RKTE material-frame Doppler law in REC's MaterialVelocity and REI Verner coefficient; INPUTS/DONORS are at the baseline. https://arxiv.org/pdf/1006.1355

## R3. Observable definitions

Take an H-only near-Maxwellian gas, nonrelativistic electrons with k_B T_m ≪ m_e c², fixed locally Planckian T_r and fixed finite shell set. β_T=1/(k_B T_m), energy E in eV. Define Z_i(β_T)=T_m^(3/2) α_i, mean capture energy m_i=K_i/α_i and W_i the nonnegative energy-resolved cross section including stimulation and successful cascade probability. This moment condition applies to successful capture; signed net photoheating has a distinct source owner. Local angular test has fixed neutral-H proper density column, fixed material speed v/c=b along tetrad z, axisymmetric unpolarized photons, no emission or scattering. It isolates the collision term.

## R4. Competing representations

(I) At fixed T_r, compare table and microscopic log-derivative (K_i/k_BT_mα_i−3/2)/r, r=T_m/T_r. (II) At fixed laboratory photon energy E_0, optical depth a(μ)=N_H D σ_H(D E_0), D=γ(1−bμ). Exact ray solution f(1,μ)=f_0(μ)e^(−a(μ)); Legendre coefficients y_l with basis sqrt(2l+1)P_l satisfy dy/ds=−A y, A_ij=<p_i a p_j>. For b=0, A=aI and every represented mode decays by the same exponential. For b>0 solve for angular crossing μ* before quadrature. Use f_0=1+P4/2 or isotropic independently, so omitted high modes can be probed.

## R5. Positive measure and dissipation

From the Maxwell factor and positive weights in R2, Z_i=C∫exp(−β_T E) W_i(dE) with C independent of T_m. Finite second exponential moment on an open temperature interval permits two differentiations: (ln Z_i)'=−m_i; (ln Z_i)''=〈E²〉−m_i². Thus dm_i/dT_m=Var(E)/(k_B T_m²)≥0, and d ln α_i/d ln T_m=−3/2 + m_i/(k_B T_m). Units are respectively eV/K and dimensionless. For angular amplitudes y, yᵀAy=〈a(Σp_l y_l)²〉≥0 so d||y||²/ds≤0. The exact directional exponential remains in [0,1] times f0. At finite L the previous norm statement alone does not enforce pointwise positivity. A fixed bounded collision operator requires neither an expansion law nor an FLRW-era switch.

## R6. Boundary and sign audit

The signed return difference has opposite signs on either side of r=1 (baseline SHELL48.csv): the log-moment proof cannot apply to it. At fixed r but changing T_r, cascading probabilities and stimulated factors vary, adding derivative terms. For monochromatic E0=χ and b→0, threshold support may have a discontinuous angular limit; derivative tests use 20 eV, away from threshold. For b≠0 away from that energy degeneracy cut only μ*∈(−1,1); b=0 needs no division by speed. RKK frame sign cross-check: for b>0 the counter-propagating ray μ=−1 has the largest material energy. Self-adjoint attenuation conserves neither photon number nor radiation energy alone, since matter absorbs them.

## R7. Source-data discriminant

probe.py uses the published 48-shell 64/128/192-point calculations, both resolved interface states. It compares a two-sided secant in temperature ratio to K_i/(k_BT_r α_i)−3/2 at r=1. The small secant bias includes the unequal positive/negative offsets. Measured values and maximum absolute error are in probe.json; the calculation rejects >2e−6. This independently recomputes a consequence of the rate model from frozen actual microscopic data, rather than rerunning its assembler.

## R8. Decision

Admit the conditional positive-measure identities and bounded projection contraction. Existing secants support source thermal-moment consistency; they do not validate canonical/finite-shell agreement. Preserve the canonical restriction r≤1, the finite atom's signed return, and the independent perturbative and directional angular routes. A measured discrepancy at finite shell cutoff or spectral order is an output. No numerical extrapolation establishes an infinite-shell limit.

## R9. Computational contract

Inputs: pinned atom.bin, T_r=3028.0305 K, r=0.99999,1,1.00001, 20/32/40/48 shells, 128 quadrature nodes (comparison 64 and 192), plus a .034 log-scale-factor span, source-matched starting gas, 1134 preparation subdivisions, native graph 281 vs 561 for shell 20. Branch/seed and boundaries exactly those in REPRODUCE.md. New shared collision comparison: N_H=1e22 m^-2, E0=20 or 13.7 eV, clip only geometric μ* to integration domain, split Gaussian rule; b=0 and finite b; convergence in angular order separately from operator accuracy. Frozen angular optical-depth step uses matrix action to a norm-relative tolerance. Expose model and discretization errors independently. RMS or absolute photon errors dimensionless.

## R10. Theory handoff

The admissible matched quantity is the local source value or photon moments at fixed observer, column and IC. Atomic source mismatch cannot be explained by changing angular closure. Restore at this branch's R10 and replay python3 research/rec_thermal_twopath_20261202/probe.py. Next C1 takes an independently executed native reference sample and fixed input identity, C5 installs callable Rust routines, C7/C8 evaluate shell and angular/graph convergence. Original next-node obligations remain attached to PR-05C2C1B2B1E1C.

## C1. Native baseline

Built the pinned Rust example in a fresh target directory; all 16 native source-reference rows reproduce the previous byte-for-byte. inputs.sha256 fixes the atomic, geometry, history and both graph fixtures. Existing residual acceptance and 281-node finite20 trajectory are the baseline. Scope is diagnostic API, coupled finite-shell graph refinement and angular collision propagation.

## C2. Equation to routines

Atom::rates forms absorption probabilities with a transposed QSS solve. Inputs::rate is the distinct original rate interpolant; multiply cm³/s by 10^−6 to compare to SI. For the bath derivative compare direct atomic K (eV m³/s) with k_BT_m(3/2+r∂_r ln α)α. Cross sections use material::verner in m² and its 13.60 eV threshold, with normal_to_material_ray in frame.rs. Solver::run_model accepts finite shell choice, independently specified mesh and central graph grouping, and the same scale-factor sampling. Native geometry and the HMLA IC are inherited measured/prescribed controls.

## C3. Discretization

At fixed neutral column, angular nodes are split at the exact material-frame H threshold; integrate each side by Gauss–Legendre. Evaluate the full characteristic exponential raywise. Build the multiplication matrix by a separate contraction in orthonormal Legendre coordinates. Control exp(−A) action by scaling to row-sum norm ≤1 and an exponential-series remainder bound. Retain L and quadrature resolution as independent inputs; compare monopole and dipole, including finite-b slopes on a smooth cross-section interval. Atomic Laguerre integration and shell truncation are recorded separately.

## C4. Schedule and resources

Fresh release target in /tmp, single-threaded jobs; at most one shell grid and one full 561-node run concurrently. Run shell N=20,32,40,48, order 128 and N48 orders 64/192, stored separately. Known graph 281 is the 1150-step finite20 run; compute 561 at identical gas start, clocks, mesh 16 and finite20. Mesh plus group are refined together, so this comparator is combined spatial/graph refinement. Save raw rows, errors and terminal states. Test layout includes the tracked Saha history fixture from rec_r3o. Numerical resource failure, if present, will be recorded as such.

## C5. Rust two-path implementation

Added the rec_thermal_twopath example and reusable compare_capture/compare_absorption API. Common input and outputs connect independently evolved harmonic absorption and directional attenuation. The direct finite-shell QSS computation has explicit quadrature validity, and preserves an absent canonical comparator above its domain. C5-build.log records successful release compilation.

## C6. Regression and domain checks

Ran complete Rust library and integration tests, including new isotropic attenuation, frame reflection, transparent-cell, invalid input and independent common-tangent comparisons. An initial compile error located a sparse checkout omission: the tracked HEI_C_FIXTURE.tsv is used by an existing test. Restored its exact directory and reran at the same tolerances. See C6-tests.log and C6-first.log.

## C7. Angular physical and atomic comparisons

The common observer, basis, energy and neutral column give an exact rest-cell reference. At 20 eV, b=0.1 and a P4 initial anisotropy, the monopole difference falls from 8.84e−8 at L=2 to roundoff at L=8. At 13.7 eV b=.02 the H threshold partitions the angular sky, and L=48 retains an absolute monopole error 0.00631 on a signal 0.29375. The q=128 source-matched finite20/32/40 runs show monotone approach on both resolved capture channels at LTE. C7.json contains signed errors and independently evolved tangent values. The new local cell exercises one material operator on prescribed geometry.

## C8. Finite graph, shell and temperature interpolation

The paired 281/561 central graphs have identical full clock vectors, x, T and Tr at initialization. 1150 live updates per graph; the 281-node trajectory is pinned to the prior commit and the 561-node trajectory is recomputed here. C8.json records terminal and max signed/absolute deviations plus direct shell 20,32,40,48 and independent Laguerre orders 64,128,192 at N48. interpolation20.csv measures the source grid consumed by the coupled solver against independent direct quadrature for the same finite atom and bath. The global QSS approximation is a model assumption.

## C9. Independent review and repair

A separate physicist reviewed C5 source. Two counterexamples reproduced on the original code: an enormous but finite column times an identically transparent cross section, and a lab photon exactly at the Verner threshold with tiny nonzero tilt. The latter requires angularly classifying the signed energy excess before rounding the transformed energy; the full-ray exact limit is half transparent, half absorbing. Evaluated beta=±1e−20 and beta=0 separately. Both failing tests and corrected release suite are archived. Matrix action now accounts for conversion from local infinity-norm tail to L2 contractivity over multiple steps. Corrected canonical-domain and shared-return documentation. All 1,344 angular rows rerun; change magnitudes vs pre-review runs in C9-audit.json. Direct atomic code and coupled 561 trajectory are byte-unchanged by the angular fix.

## C10. Native REC node and restart

On the 561-node graph 1150 native steps finished at x_e=0.156665224774, T_m=3027.89241934 K. Relative to the pinned 281 configuration at the same clock and IC, endpoint dx=7.35592e-06 and dT=5.57889e-06 K. Minimum live stock 0.5506184. At 48 shells and 192 Laguerre nodes the successful alpha relative differences against the native HyRec bath are -1.94962% and -2.76610%; finite-grid alpha interpolation at N20 is below 3.14e−6 for the six sampled near-bath channel/ratio pairs. The 561/281 comparison includes mesh and grouping refinement. It does not isolate temporal error or the asymptotic shell tail.

The separate angular calculation reveals smooth versus threshold-limited convergence; both propagators use the full fixed local opacity and exact common initial data, with spectral truncation in the harmonic lane. REPRODUCE.md covers all runs. 170 release library/integration tests passed after the reviewer fixes. Original PR-05C2C1B2B1E1C partial. Next source discrimination: matched N40/48 or larger finite-atom trajectories with both graph resolutions; prior preparation/helium/continuum obligations remain. Continue source matching before replacing any actual gas owner.
