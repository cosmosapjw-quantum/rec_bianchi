# Offline Rust
From repo root:
    cargo test --offline --locked --release --manifest-path rust/rec_microphysics/Cargo.toml --lib --tests --no-fail-fast
    cargo build --offline --locked --release --manifest-path rust/rec_microphysics/Cargo.toml --example rec_autonomous --example rec_integrated

Run target/release/examples/rec_autonomous (or under CARGO_TARGET_DIR) with:
    reference
    memory-actual
    local-response
    start-scan .034 1134 8 281
    start-scan .044 1467 8 281
    .034 1134 8 281 0 16             # expected refusal
    .044 1467 8 281 0 16             # expected refusal
    .034 1134 8 281 64 16            # expected refusal
    .034 1134 8 281 200 16
    .034 1134 8 281 600 16
    .034 1134 16 561 600 16
    .034 2268 8 281 1200 16
    .044 1467 8 281 600 16
    .034 1134 16 561 1134 16
    finite .034 1134 8 281 20 16
    finite .044 1467 8 281 20 16
    finite .034 1134 8 281 32 16
    continuum
    continuum-run 64 128
    continuum-run 128 256
    continuum-run 192 512
    continuum-run 192 1024
    ff 4096
    moving-cell 512

Run rec_integrated 48 for microscopic finite shell checks. Simulation requires only Rust std and bundled source-qualified input data; original test fixture paths in backup included. Optional python verify.py rechecks evidence (numpy), exporter requires original source owners for regeneration only. Read REPORT.md for physical limits. No production switch.
