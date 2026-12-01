# Reproduction

From repo root: cd rust/rec_microphysics. All new kernels use only Rust std and checked-in fixtures (include_bytes / include_str). No donor repositories, Python/FFI runtime, or package downloads needed. Cargo dependencies are empty. Build with Rust >=1.94. To isolate, copy Cargo.toml, Cargo.lock, src, data, tests, examples into a fresh directory. Use a new CARGO_TARGET_DIR.

    cargo test --offline --locked --release
    cargo run --offline --locked --release --example rec_integrated -- 20
    cargo run --offline --locked --release --example rec_integrated -- 32
    cargo run --offline --locked --release --example rec_integrated -- 40
    cargo run --offline --locked --release --example rec_audit
    cargo run --offline --locked --release --example rec_line -- replay
    cargo run --offline --locked --release --example rec_line -- 20 140 0.05 320
    cargo run --offline --locked --release --example rec_line -- 20 140 0.05 640
    cargo run --offline --locked --release --example rec_line -- 20 561 0.05 320 16
    cargo run --offline --locked --release --example rec_line -- 32 140 0.05 320

Example rec_line emits CSV on stdout and timing on stderr. LIVE_V2_* are the four final scientific lanes with explicit atomic energy ledger. The subsequent final acceptance checks apply stricter finite ledger guards without changing the equations. LIVE20_* are superseded exploratory runs (late Saha preparation, grouped faces); LIVE_EARLY* corrected the initialization/faces before final ledger correction. They are retained for history, not reproduction targets of final source. BUILD_FAILURE* and AUDIT_FAR_WING_REFUSAL preserve failed attempts.

Offline reference generation/export used Python and the pinned original sources on the workstation, not runtime. See export_reference.py, BINARY_BINDING.json and QUADRATURE.json. For independent 70-digit comparison, run radial_audit.py from research/rec_rust_integrated_20261201; requires the previous atomic_extension.py, NumPy and mpmath. The file records 30 distinct sample comparisons. The original donor paths are provenance only. Source identities, binary SHA-256 and raw evidence are preserved. Timings depend on concurrency/CPU and are not equal-error benchmark claims.
