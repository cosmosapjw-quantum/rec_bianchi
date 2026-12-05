# REC_BIANCHI RKTE 공동 개발계획

기준일: 2026-12-05 (Asia/Seoul). 이 문서는 BASS 저장소를 공동 실행의 진입점으로 사용하면서 REC_BIANCHI의 독립 원자·복사·열 진화 소유권을 보존하는 개발계획이다. 범위는 최신 실제 코드와 RKTE 이론을 연결한 실행 과제 및 계약이다. 새로운 물리 결과를 이미 구현·검증한 것으로 표시하지 않는다.

## 1. 기준과 과학적 목표

기준 branch는 `research/rec-thermal-twopath-20261202`, commit은 `72ff20db50548eb7b2717eecc57ab0bd220b98fc`, tree는 `c6397aa3a878236db5ab64899cce0c97cf789969`다. 이 branch는 독립 native 누적 tip `946199bfb2fbc536779f9a946d721757d87df6eb`의 20개 후속 commit을 포함한다. 이전 `README.md`, `docs/CURRENT_STATE.md`의 v0.75 문장은 원래 owner-swap 미해결 상태의 기록으로 유지하되 최신 실행 가능 경로의 전체 상태로 읽지 않는다.

원래 목표는 모든 Bianchi 배경에서 정확한 원자 물리와 각도·주파수 복사를 결합하는 재결합 계산이다. 최신 native H-only 313-population/314-outgoing-history 경로, 근접 열평형의 유한 원자 비교, 유한 tilt 광흡수 경로는 이 목표를 향한 부분 구현이다. 이 계획으로 원래 `PR-05C2C1B2B1E1C`의 `PARTIAL_ADVANCE_NOT_ADMITTED` 상태나 `completed_original_nodes_delta=0`을 바꾸지 않는다. 기존 `docs/ROADMAP_12PR.md`의 FLRW, II, V/VII_h, exceptional VI_-1/9 및 IX recollapse를 포함한 all-11 목표도 보존한다.

| 입력 계보 | 실제 범위 | 이번 결정 |
|---|---|---|
| 72ff20db 누적 native baseline | 자체 source/population/thermal 연구, prescribed geometry, H-only; thermal 두 경로 비교 | 실행 계획의 기준 |
| 946199bf autonomous predecessor | native 313 populations, 314 history channels, local continuum/frame checks | 72ff가 포함하는 증거로 재사용 |
| R160 `f8edced996c12efa2084ba36af3b7858a038fdee` | 별도 branch의 `rec_early_history.rs --columns z` 추가 | 72ff에 합쳐졌다고 가정하지 않음. REC.R1에서 단일-file donor 검토 |
| `rec_early_history` 현행 기본 | supplied `z,xe` history + 상단 Saha 확장, `eta,xe_per_H` 출력 | 외부 history provider; 독립 진화라는 이름 금지 |
| `rec_owned_history` | 독립 reduced H/Tm, neutral He, prescribed LRS-I, 900≤z≤1600, abs(shear/H_initial)≤0.02 | 제한된 자체 진화 capability |
| REC→REI C2G boundary | 자체 H-only QSS HMLA+Tm, neutral He, AX01 proton-mass H/4He inventory, z=20 slice | 초기 slice 소비와 원본 history provenance 구분 |
| `rec.primordial.rei_boundary.v1` | 고정 original-HyRec comparison, 고정 시나리오/조성, activation disabled | 변경하지 않는 역사적 계약; 일반 교환 schema로 확대 금지 |

직접 읽은 원본, blob SHA, byte SHA-256 및 branch 비교는 이 변경과 함께 보관되는 조사 manifest가 권위다. source identity와 새 계획의 내용은 구분한다.

## 2. RKTE 이관의 수학적 기준

서명은 `(-,+,+,+)`, 밀도는 물질 rest density, 온도는 K다. SI 단위를 기본으로 쓰되 native 원자 에너지 eV 및 계수 eV·m³/s는 변환을 명시한다. `eta`라는 이름은 conformal time의 증거가 아니며, 현행 REC history에서 `eta=ln(a/a_emit)`다. 배경 `H=0`에서 미시 반응률이 특이해지는 것이 아니라 H로 나눈 chart가 적용되지 않는 것이다.

물질 proper time에 정의된 species source와 광선 collision clock은 서로 다른 연산이다. 균질 scalar source는 `(R-theta_U*n)/gamma`, normal-frame 광자의 물질-frame 에너지는 `E_U=D E_N`, `D=gamma(1-beta·n)`다. smooth photon collision에 D를 적용한 뒤 sharp-line delta Jacobian `1/D`가 필요한 경우에만 한 번 추가한다. 실제 `frame.rs`는 이 구분을 이미 구현한다.

`x_e=n_e/n_H`에서 두 밀도는 같은 rest frame과 같은 epoch를 사용한다. helium abundance가 per-He인지 per-H인지, 핵질량을 어떻게 사용했는지와 `Y_He→f_He` 변환을 파일에 기록한다. photon energy, radiation angular moments, species, 열과 binding energy는 같은 event measure의 다리별 변화를 한 번씩만 합친다. 두 번 더한 balanced pair도 총 보존식은 통과할 수 있으므로 leg identity와 개별 gross exchange를 확인한다.

단일 bolometric J는 일반 photoionization/heating을 닫지 못한다. 단면적의 에너지 가중과 Doppler-shifted threshold가 남아 있기 때문이다. 같은 낮은 moments를 가진 두 분포가 다른 반응률을 줄 수 있다는 현재 witness를 보존한다. 고정 opacity Galerkin 행렬의 양의 준정부호성은 L² contraction을 보일 뿐, 재구성된 분포의 점별 양성이나 연속체 정확도를 보이지 않는다.

원자 포획의 thermal derivative는 고정 radiation bath와 양의 성공 포획 measure에서만 사용한다. signed return/net heating에 같은 log-moment 증명을 적용하지 않는다. causal history의 local frozen-history response, 전체 discrete accepted-trajectory derivative, continuum error bound도 세 상태로 분리한다. 이 식과 전제의 상세 유도는 [Dossier XIV](../dossier/Dossier_XIV_REC_RKTE_Extension.tex)에 둔다.

## 3. 실행 순서와 소유권

첫 wave는 REC.R1과 REC.R3이다. BASS 전체 solver나 full CMB baseline의 완료를 기다리지 않는다. BASS에서 실행할 때도 각 repo의 source pin, worktree, working directory와 test target은 분리하며, 하나의 프로세스가 다른 repo의 원자 source owner를 대체하지 않는다.

```mermaid
flowchart TD
  R1["R1 권위와 export"] --> R2["R2 시계와 교환"]
  R3["R3 원자 source"] --> R4["R4 spectral closure"]
  R2 --> R4
  R2 --> R5["R5 causal history"]
  R3 --> R5
  R4 --> R6["R6 goal adjoint"]
  R5 --> R6
  R4 --> R7["R7 owner swap"]
  R5 --> R7
  R3 --> R7
  R6 --> R8["R8 H/He와 Bianchi"]
  R7 --> R8
```

R6의 관측량 인증은 R7의 유한 forward integration을 막는 보편적인 선행조건이 아니다. R8에서 해당 인증을 주장할 때 실제 goal budget과 연결한다. R3와 R4는 `autonomous/thermal_twopath.rs`를 공유하므로 순차이며, R5 이후 R6은 새 adjoint 경로, R7은 실제 solver/line 경로를 맡는다. 공동 DAG의 path ownership을 확인한 뒤 실제 변경을 시작한다.

아래 모든 새 과제의 science status는 **planned**다. “기존 명령”은 baseline에 파일/target이 실제 존재한다는 뜻이고 이번 문서에서 실행했다는 뜻은 아니다. “제안 명령”은 해당 구현이 생긴 후 실행할 명령이다.

### REC.R1. 최신 REC 권위와 history provider/export 계보 고정

선행: 없음 — 독립 착수. 원 DAG: PR-05: BackgroundSnapshot/RadiationFeedback trajectory interface; PR-11: equation/provenance census; PR-12: deterministic manifests/release integration.

산출물: REC source/provider manifest with exact commits and data hashes; Explicit decision and isolated port, if qualified, of --columns z donor; Separate supplied-history, Saha-equilibrium and independently-evolved provider tags.

실제/신설 소유 경로:

- `PLAN-NEXT.md`
- `docs/plans/2026-12-05-rkte-co-development.md`
- `docs/REC_RUNTIME_OWNERSHIP.md`
- `rust/rec_microphysics/src/bin/rec_early_history.rs`
- `rust/rec_microphysics/tests/r153_saha.rs`

완료판정:

- Confirm cumulative baseline/tree and preserve previous branch/worktree; no silent promotion from README date.
- Read the single-file R160 diff against baseline; document --columns z as absent until an isolated qualified port is committed.
- The eta/xe legacy output keeps its default and exact history knots; any z/xe/Tb export explicitly names clock, x_e per proper H, Tb kelvin, mass convention, interpolation and producing provider.
- An externally supplied HyRec history never receives an independent_native provider tag.
- Preserve original PR-05C2C1B2B1E1C = PARTIAL_ADVANCE_NOT_ADMITTED and completed_original_nodes_delta=0.

관련 실행:

- **기존 명령·실행은 미수행**: `cargo test --release --locked --manifest-path rust/rec_microphysics/Cargo.toml --test r153_saha early_table_joins_without_smoothing_and_keeps_history_knots -- --exact` — Existing supplied-history/Saha join contract; requires tracked 8001-row CSV.
- **기존 명령·실행은 미수행**: `cargo test --release --locked --manifest-path rust/rec_microphysics/Cargo.toml --test frame ray_and_worldline_factors_scale_distinct_sources -- --exact` — Cheap actual material-clock API contract; no external history.

자원 범위: Read-only provenance and bounded test; no full trajectory campaign.

### REC.R2. 물질 고유시계·조성·배경 및 삼중 repo 교환 계약 구현

선행: REC.R1. 원 DAG: PR-05A: typed public schemas and source ownership; PR-05B2/B3: typed history; PR-06: FLRW monolithic parity.

산출물: REC adapter for explicit geometry/background and thermal-ionization history; Positive/negative exchange fixtures with source and consumer receipts; Normalized H/He inventory and proper-density/clock conversion map.

실제/신설 소유 경로:

- `rust/rec_microphysics/src/frame.rs`
- `rust/rec_microphysics/src/rec_integrated/geometry.rs`
- `rust/rec_microphysics/src/tri_repo_exchange.rs`
- `rust/rec_microphysics/tests/tri_repo_exchange.rs`
- `docs/REC_REI_INDEPENDENT_BOUNDARY.md`

완료판정:

- Use proper n_e and n_H with x_e=n_e/n_H; record helium fractions per H versus per He and exact nuclear-mass convention.
- Scalar homogeneous density source uses (R-theta_U*n)/gamma; photon ray collision uses D=gamma*(1-beta dot n). Sharp-line delta Jacobian is separate and applied once.
- Declare N=ln(a/a_ref), redshift chart, physical normal time and material proper time explicitly; reject missing conversion instead of treating eta as conformal time.
- Mismatch of cosmology, abundance convention, epoch, geometry hash or provider class is rejected; a conversion must be explicit and separately receipted.
- Historical z=20 source-conditioned schema and its disabled activation remain unchanged; shared generic schema is a new capability.
- A singular or recollapsing H chart is refused unless a qualified non-H-divided clock is supplied.

관련 실행:

- **기존 명령·실행은 미수행**: `cargo test --release --locked --manifest-path rust/rec_microphysics/Cargo.toml --test frame` — Existing finite-tilt four-vector, ray/worldline and domain tests.
- **구현 후 제안 명령**: `cargo test --release --locked --manifest-path rust/rec_microphysics/Cargo.toml --test tri_repo_exchange` — New import/export schema fixtures; command is not yet an existing test target.

외부 계약: Shared schema and pinned exchange fixture supplied by BASS integration task; no full BASS solver completion required..

자원 범위: Small parser and API fixtures; binary64; current tolerances preserved.

### REC.R3. 원자 포획·열원 source matching과 split-domain 소유권 대조

선행: 없음 — 독립 착수. 원 DAG: PR-05C2C1B2B1E1C/C1-C3: exact support, native exterior, interior atomic deposition; PR-06: source/Jacobian convergence.

산출물: Source-matched local capture/energy derivatives at fixed Tr and IC; Separate shell-cutoff, atomic-quadrature, interpolant and graph-comparison receipts; Native exterior/interior ownership registry retaining original spike support.

실제/신설 소유 경로:

- `rust/rec_microphysics/src/rec_integrated/autonomous/atom.rs`
- `rust/rec_microphysics/src/rec_integrated/autonomous/mod.rs`
- `rust/rec_microphysics/src/rec_integrated/autonomous/thermal_twopath.rs`
- `rust/rec_microphysics/tests/thermal_twopath.rs`
- `docs/PR05C2C1B2B1E1C_SPLIT_DOMAIN_REPLACEMENT_PLAN.md`

완료판정:

- Compare cm^3/s table capture with m^3/s microscopic capture using exactly 1e-6; energy-rate uses eV m^3/s and explicit eV-to-joule conversion.
- Apply the positive Laplace-measure thermal derivative identity only to successful capture at fixed Tr and a fixed finite atom with finite moments; never to signed net return.
- Do not absorb canonical versus finite-shell mismatch into angular closure or fit away the recorded -1.94962%/-2.76610% N48/q192 differences.
- Matched N40/48 or higher trajectories are a separately authorized scientific node with identical geometry, IC and clocks; recorded 281/561 difference alone is not temporal or infinite-shell error.
- Keep spikes136..143, two crossing edges(135,136)/(143,144), immutable primitive data and single physical owner per channel; no operator disabled by this source comparison.

관련 실행:

- **기존 명령·실행은 미수행**: `cargo test --release --locked --manifest-path rust/rec_microphysics/Cargo.toml --test thermal_twopath common_tangent_has_proper_normalization_and_collision_sign -- --exact` — Existing local fixed-bath tangent/sign test only.
- **기존 명령·실행은 미수행**: `cargo test --release --locked --manifest-path rust/rec_microphysics/Cargo.toml --test autonomous_research actual_native_16_source_parity -- --exact` — Existing 16-row source parity; replay only when affected input/operator changes.

자원 범위: Small source kernels first. Larger shell/graph trajectories are planned and not auto-launched.

### REC.R4. 주파수 문턱과 유한 tilt를 보존하는 각도 closure

선행: REC.R2, REC.R3. 원 DAG: PR-05C2C0: explicit scalar isotropic-source closure; PR-05C2C1A/B1: characteristic face and native-spike transfer; PR-07/08: finite-tilt and class-B regression.

산출물: Source/detector-matched frequency-angle resolution contract; Nonclosure witness and threshold-split fixture; Separate projection, operator, quadrature and reconstruction diagnostics.

실제/신설 소유 경로:

- `rust/rec_microphysics/src/rec_integrated/autonomous/thermal_twopath.rs`
- `rust/rec_microphysics/src/rec_integrated/geometry.rs`
- `rust/rec_microphysics/tests/thermal_twopath.rs`
- `rust/rec_microphysics/tests/rec_integrated_research.rs`

완료판정:

- Keep full spectral cross-section weighting and D-shifted thresholds; bolometric J alone is not a photoionization/heating input.
- Preserve beta=0, transparent opacity with huge finite column, beta=+/-1e-20 at exact threshold, reflected rays and invalid-state negative controls.
- At fixed E0,column,geometry and initial distribution compare exact directional exponential with finite Legendre matrix; record L and quadrature independently.
- Finite positive semidefinite opacity matrix proves L2 contraction only; do not claim reconstructed pointwise positivity or continuum accuracy from it.
- Keep the recorded L48 threshold error0.00631 on signal0.29375 as a failing low-order-accuracy discriminant; no tolerance relaxation or smoothing to remove it.

관련 실행:

- **기존 명령·실행은 미수행**: `cargo test --release --locked --manifest-path rust/rec_microphysics/Cargo.toml --test thermal_twopath` — Six bounded existing threshold, transparency, reflection, positivity-input and tangent tests.
- **구현 후 제안 명령**: `cargo test --release --locked --manifest-path rust/rec_microphysics/Cargo.toml --test tri_repo_exchange spectral_threshold_metadata_is_required -- --exact` — Future schema/consumer negative control for omitted spectral information.

자원 범위: Finite angular cells only; full anisotropic cosmology excluded until downstream coverage task.

### REC.R5. 인과적 accepted history와 완전 JVP·restart 연결

선행: REC.R2, REC.R3. 원 DAG: PR-05B2/B3: causal characteristic history and XOR ownership; PR-05C1: exactly-once macro history; PR-05C2C1B2B1E1C/C5-C6: restart and dynamic macro.

산출물: History provenance with initial memory, accepted intervals, boundary and interpolation identity; JVP for actual delayed coupled residual, including changed history where applicable; Append/reject/rollback/restart receipts with one accepted write.

실제/신설 소유 경로:

- `rust/rec_microphysics/src/rec_integrated/autonomous/history.rs`
- `rust/rec_microphysics/src/rec_integrated/autonomous/solver.rs`
- `rust/rec_microphysics/tests/autonomous_research.rs`
- `rust/rec_microphysics/tests/tri_repo_history.rs`

완료판정:

- Initial history and finite preparation epoch remain explicit; failed zero-preparation lane is preserved as refusal rather than patched by an undeclared source.
- Distinguish positive delay measure from signed receiver weights and preserve causal support.
- The existing local_response_audit freezes old accepted history; it cannot certify derivatives of the full multistep trajectory.
- Exactly-once append, rejected-step no-append, event rollback and restart equality must be demonstrated for the new coupled history owner before swap.
- No Markov closure is promoted without an estimated or bounded memory remainder for the specified output and time window.

관련 실행:

- **기존 명령·실행은 미수행**: `cargo test --release --locked --manifest-path rust/rec_microphysics/Cargo.toml --test autonomous_research actual_delayed_sources_and_local_implicit_response -- --exact` — Existing delayed source/local response evidence with fixed history; limited scope.
- **구현 후 제안 명령**: `cargo test --release --locked --manifest-path rust/rec_microphysics/Cargo.toml --test tri_repo_history` — New full accepted-history transaction/JVP tests; target does not yet exist.

자원 범위: Short reproducible history fixtures; no full-history campaign by plan creation.

### REC.R6. 관측량별 유한 궤적 adjoint와 오차 예산

선행: REC.R4, REC.R5. 원 DAG: PR-06: visibility/source/Jacobian convergence; PR-11: equation/proof/provenance census.

산출물: Finite-system adjoint and residual identity for the actual clock/mass matrix; Separate local frozen-history, full discrete-trajectory and continuum-bound status; Goal-error report with IC, history, source, projection, time and detector-tail terms.

실제/신설 소유 경로:

- `rust/rec_microphysics/src/rec_integrated/autonomous/adjoint.rs`
- `rust/rec_microphysics/tests/tri_repo_goal_adjoint.rs`
- `docs/research/REC_GOAL_ERROR_CONTRACT.md`

완료판정:

- For M*e_dot+K*e=r use -d(M^T z)/dt+K^T z=ell, with terminal M(T)^T z(T)=ell_T; covector q=M^Tz has no separately added Mdot term.
- Actual nonlinear/DAE residual and accepted-history derivative must replace a toy independent ODE; event or active-branch changes are declared.
- Check a nonconstant mass matrix and independent finite differences on a bounded differentiable trajectory; do not certify a history derivative using the old local_response_audit.
- A computable finite reference estimator is labelled estimate until residual, adjoint, quadrature and reference errors are controlled; continuum certificate additionally needs closure and detector-tail control.
- No new universal numeric tolerance is invented; new goal budget is fixed in the task input before calculation and recorded alongside unchanged original gates.

관련 실행:

- **구현 후 제안 명령**: `cargo test --release --locked --manifest-path rust/rec_microphysics/Cargo.toml --test tri_repo_goal_adjoint` — New variable-mass/history discrete-adjoint discriminant; no existing execution claimed.

외부 계약: Consumer goal/detector and clock contract; not a prerequisite for every forward-physics integration..

자원 범위: Small finite trajectory first; full inverse/inference campaign remains separate.

### REC.R7. 비중복 owner swap 및 BASS·REI 유한 결합 실증

선행: REC.R3, REC.R4, REC.R5. 원 DAG: PR-05C2C1B2B1E1C/C4-C6: crossing, owner-swap, dynamic macro; PR-06: FLRW monolithic parity; PR-07: Bianchi-II coupled regression.

산출물: Single-owner interface packet with exact number/energy/four-force ledger; One bounded coupled REC background/thermal history and matched reference; Receipt for REC export consumed by BASS and initial-slice import by REI.

실제/신설 소유 경로:

- `rust/rec_microphysics/src/rec_integrated/autonomous/solver.rs`
- `rust/rec_microphysics/src/rec_integrated/line.rs`
- `rust/rec_microphysics/src/rei_f05_material.rs`
- `rust/rec_microphysics/tests/tri_repo_owner_swap.rs`
- `docs/PR05C2C1B2B1E1C_SPLIT_DOMAIN_REPLACEMENT_PLAN.md`

완료판정:

- Disable a legacy term only in the same admitted change that supplies replacement residual, analytic JVP, photon number/energy/four-force ledger, restart and primitive/direct/Schur parity.
- Two crossing edges have one owner; pure representation crossing carries zero atomic source and equal/opposite exact transported energy.
- Individual exchange legs and gross scales are checked as well as total balance, since duplicated balanced pairs can leave a zero total residual.
- Interface-off, zero-tilt and FLRW limits must pass original tolerances; preserve the old v0.75 no-go record.
- REC owns independent recombination evolution and radiation. BASS supplies geometry and consumes admitted feedback; REI imports a qualified initial slice without seizing REC radiation ownership.
- A successful bounded fixture advances only its named original obligation; it does not close full H/He, all-Bianchi, Einstein feedback or CMB inference.

관련 실행:

- **기존 명령·실행은 미수행**: `cargo test --release --locked --manifest-path rust/rec_microphysics/Cargo.toml --test autonomous_research actual_native_16_source_parity -- --exact` — Existing source-operator comparator; not a substitute for owner swap.
- **구현 후 제안 명령**: `cargo test --release --locked --manifest-path rust/rec_microphysics/Cargo.toml --test tri_repo_owner_swap` — New same-residual ownership/JVP/ledger/restart integration checks.

외부 계약: Qualified BASS background and feedback API; Qualified REI boundary consumer at same composition/epoch.

자원 범위: One scoped source-derived fixture before any extended cosmological campaign.

### REC.R8. H/He 시간진화와 Bianchi별 생산 범위 확장

선행: REC.R6, REC.R7. 원 DAG: PR-06: FLRW monolithic parity; PR-07: Bianchi II; PR-08: class B V/VII_h; PR-09: exceptional VI_-1/9; PR-10: all-11 and IX recollapse; PR-11: proof/provenance census; PR-12: performance/restart/release.

산출물: Capability matrix for full/reduced atom, He chronology, radiation, geometry and goal; Ordered family-specific implementation and reference comparisons; Admitted single-repo and tri-repo release receipts.

실제/신설 소유 경로:

- `docs/ROADMAP_12PR.md`
- `docs/research/REC_CAPABILITY_MATRIX.md`
- `rust/rec_microphysics/src/rec_integrated/material.rs`
- `rust/rec_microphysics/tests/tri_repo_capabilities.rs`

완료판정:

- Qualify dynamic He I/II/III rate feedback separately from Saha equilibrium, LTE continuum tracers, neutral-He H-only evolution and externally supplied histories.
- Preserve the original family sequence FLRW->II->V/VII_h->exceptional VI_-1/9->all11/IX, with exact geometry/constraint/clock support per branch.
- At H=0 keep physical proper-time rate definitions regular; do not continue an N=ln(a) chart through recollapse without a qualified chart change.
- Compare external codes only on genuinely matched physics, constants, thermal inputs, IC/BC and observables; a same-code replay is not an independent comparator.
- CPU/GPU choices and optimization keep existing FP64, tolerances, accumulation and physics ownership; no backend speed claim without matched-workload measurements.
- Claim full CMB/Einstein/inference only when the corresponding BASS consumer and all actual sources are admitted; planning completion changes no science gate.

관련 실행:

- **구현 후 제안 명령**: `cargo test --release --locked --manifest-path rust/rec_microphysics/Cargo.toml --test tri_repo_capabilities` — New capability refusal/admission tests; extended family campaigns require their own pinned inputs.

외부 계약: BASS family-specific geometry/observer/LOS capabilities; REI full-history science where claimed.

자원 범위: Separate finite family tasks; no all11/heavy suite automatically launched by this plan.

## 4. 증거 재사용과 완료 해석

현행 thermal 연구는 170개 release library/integration tests 통과, 281/561 graph 비교, N48/q192 source 차이, threshold 각도 비교를 기록한다. 이는 `research/rec_thermal_twopath_20261202/LOOP.md`와 `ORIGINAL_DAG_DELTA.json`의 **기존 실행 기록**이다. 계획을 조판하거나 schema를 검사한 결과로 이 물리 결과를 새로 검증했다고 세지 않는다. 원자 source, 입력, 실행환경이 바뀌지 않으면 해당 수치 캠페인을 반복하지 않는다.

기존 tolerance를 완화하지 않는다. 새 관측량이나 model에 과거 tolerance가 정의되어 있지 않으면 task input에서 의미 있는 budget을 먼저 고정한다. 정확한 부호, species identity, 단위, provider 불일치 같은 의미론적 계약은 숫자 residual과 별개다. 미래 과제가 완료되면 정확한 code commit, fixture hashes, commands, exit status 및 실제 지원범위로 상태를 갱신한다.

`schemas/rec_primordial_rei_boundary_v1.schema.json`의 고정 시나리오와 activation disabled를 새 일반 exchange schema로 완화하지 않는다. 공급자·소비자 개발은 가능하지만 현재 허용되지 않은 historical payload를 생산용으로 채택하는 행위는 별도 과제의 명시적 결정이다. GPU/CPU·정밀도·누적순서·불변 rate tables의 기존 소유권도 문서 개편만으로 바뀌지 않는다.

## 5. 읽기 순서와 참조

- 실행 진입점: `PLAN-NEXT.md`.
- 이 계획의 이론: `docs/dossier/Dossier_XIV_REC_RKTE_Extension.tex`.
- 독립 runtime: `docs/REC_RUNTIME_OWNERSHIP.md`.
- 원래 owner-swap 의무: `docs/PR05C2C1B2B1E1C_SPLIT_DOMAIN_REPLACEMENT_PLAN.md`.
- 전체 원 목표: `docs/ROADMAP_12PR.md`.
- 최신 실제 local science: `research/rec_autonomous_rust_20261202/REPORT.md`, `research/rec_thermal_twopath_20261202/LOOP.md`.
- BASS dossier III의 atomic/cascade/radiation-weighted rate 유도와 2026-12-05 RKTE–BHIF 최종판은 donor다. 내부 derivation, source-supported identity, 유한 계산, 구현 검증 및 unresolved 전체 continuum 주장을 구분한다.

