# REC_BIANCHI next development entry

기준일: 2026-12-05 (Asia/Seoul).

현재 공동 개발계획은 [RKTE 공동 개발계획](docs/plans/2026-12-05-rkte-co-development.md)이며, 이론과 전제는 [Dossier XIV](docs/dossier/Dossier_XIV_REC_RKTE_Extension.tex)에 있다. BASS 저장소의 공동 DAG가 세 repo의 branch/worktree와 exchange 의존을 조정하되 REC는 자체 원자·복사·열 진화의 소유자다.

과학 기준은 `research/rec-thermal-twopath-20261202`의 `72ff20db50548eb7b2717eecc57ab0bd220b98fc`이다. 원래 `PR-05C2C1B2B1E1C`는 `PARTIAL_ADVANCE_NOT_ADMITTED`이고 completed-node delta는 0이다. 최신 native 경로의 부분 성과와 이 원래 admission 의무를 함께 읽는다.

## 현재와 후속 개발의 수치 엔진

이제 최종 물리·적분·축약·과학 검증·성능 측정은 Rust에서 실행한다. Python은 선택적 입력·호출·표시 프런트엔드만 담당한다. 각 노드에서 연속 데이터 배치, SIMD 적용 지점과 병렬 가능한 독립 축, 작은 문제의 직렬 경로, 같은 정확도의 비용과 메모리를 실제로 점검한다. 적분기 분기는 동일 RHS의 강성·오차·연산량에 따른다. [Rust 실행 계약](research/rec_r1_qualified_history_20261205/RUST_RUNTIME.md)과 [네이티브 재현 명령](research/rec_r1_qualified_history_20261205/CONTINUE.md)을 잇는다.

## 현 브랜치의 REC.R1 실행 결과

2026-12-05 REC.R1의 provider 및 export 조건을 충족했다. 8,001개 원본 (z, x_e, T_m) knot와 45개의 평형 prefix를 대조했고 기존 eta 출력의 byte identity를 확인했다. 재실행 명령, 다음 노드와 원래 owner-swap 상태는 [현지 인계](research/rec_r1_qualified_history_20261205/CONTINUE.md)에 있다. 아래는 선행 dossier를 작성했을 당시의 초기 wave다.

## dossier 작성 시 착수 가능한 작업

1. **REC.R1** — 최신 source/provider identity를 고정하고 R160의 별도 `--columns z` exporter를 검토한다. 현재 baseline에 이미 들어 있다고 가정하지 않는다. Legacy eta/xe 출력과 supplied-history provenance를 보존한다.
2. **REC.R3** — 고정 bath와 같은 초기조건에서 원자 포획·열원의 source matching을 진행한다. 현행 N48/q192 차이와 281/561 graph 차이는 서로 다른 오차이며, 무조건 같은 종류로 합치지 않는다.

두 과제는 BASS 전체 solver 완료에 의존하지 않는다. 이후 R2 clock/exchange, R4 spectral closure, R5 causal history를 연결하고 R7의 실제 single-owner forward residual을 완성한다. R6 goal adjoint는 별도 과제이며 모든 forward 개발을 기다리게 하는 포괄적인 gate가 아니다.

## 검증과 실행 범위

가장 작은 기존 clock API 확인 명령은 다음과 같다. 이 진입문서의 작성 자체로 실행 결과를 주장하지 않는다.

```sh
cargo test --release --locked --manifest-path rust/rec_microphysics/Cargo.toml --test frame ray_and_worldline_factors_scale_distinct_sources -- --exact
```

R160 export를 실제 변경할 때에는 계획에 지정된 기존 `r153_saha` join test와 새 export fixture를 확인한다. 계획 수립을 이유로 전체 원자·all-Bianchi·CMB 캠페인을 반복하지 않는다.

독립 runtime 계약은 [REC_RUNTIME_OWNERSHIP](docs/REC_RUNTIME_OWNERSHIP.md), 원래 12개 PR 목표는 [ROADMAP_12PR](docs/ROADMAP_12PR.md), owner swap은 [split-domain plan](docs/PR05C2C1B2B1E1C_SPLIT_DOMAIN_REPLACEMENT_PLAN.md)을 따른다. 새로운 모든 science task는 **planned**이며 기존 rate tables, precision, tolerances와 historical failure/admission 기록은 유지한다.

