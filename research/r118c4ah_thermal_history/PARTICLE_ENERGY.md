# R118-C4AH parent continuation: particle energy and table-domain diagnosis

## Direct derivation (fixed microscopic kernel)
Let the three-dimensional Maxwellian electron energy density be f_T(E)=2 E^(1/2) exp[-E/(k_B T)]/[sqrt(pi)(k_B T)^(3/2)].
For a nonnegative temperature-independent microscopic capture kernel K(E)=sigma(E) v(E), define alpha(T)=integral K(E) f_T(E) dE.
Assuming differentiation under the integral is justified by an integrable dominating function,
k_B T^2 alpha'(T)=integral E K(E) f_T(E) dE-(3/2) k_B T alpha(T).
Thus the captured-electron mean kinetic energy is
  <E>_capture = k_B T [3/2 + d ln alpha/d ln T].
This is a derived identity, not an imported theorem about an effective multilevel or net recombination rate.
For alpha=A T^beta the value is (3/2+beta) k_B T. The example beta=-1/2 gives k_B T, not (3/2)k_B T.
Consequently, specifying E_kin=(3/2) k_B T Delta x is a particular kinetic exchange closure; Maxwellian input alone does not justify it.

## Source verification
Primary paper: J. LaMothe and G. J. Ferland, State-specific Hydrogenic Recombination Cooling Coefficients for a Wide Range of Conditions, PASP113,165-168(2001), DOI10.1086/318623.
Publisher record and NASA full primary paper independently located:
https://beta.iopscience.iop.org/article/10.1086/318623
https://ntrs.nasa.gov/api/citations/20020034953/downloads/20020034953.pdf
The paper distinguishes state-specific recombination-rate and energy-weighted cooling integrals; the ratio varies with level/temperature. It does not certify the C4AH phenomenological net-particle closure.
Search result date labels were not used to replace the publication date.

## REC route decision
An inadmissible first Newton trial is not evidence of absence of an admissible root.
REC therefore solved five HII roots at fixed admissible temperatures and measured the thermal residual, including the upper spectral/atomic table boundary.
The agent reports a local boundary residual and a required kinetic exchange; its numerical source record must supply exact values, input identity and intervals.
The finite scan does not establish a global root-exclusion theorem.
Keep the originally compensated, zero-owned-kinetic route unresolved at the tested boundary; execute the explicitly named kinetic exchange comparison and fixed-temperature refinement under their own contracts.
Preserve the temperature table domain [0.1,1.0] in T_m/T_r and do not clamp or extrapolate to manufacture a solution.

## Review status
Parent direct derivation plus primary-source reading, same conversation context.
No claim of a new no-go, microscopic kinetic closure completion, or original DAG admission.
