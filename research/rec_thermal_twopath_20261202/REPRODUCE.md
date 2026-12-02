# REC thermal and angular experiment

Starting at repository root, use a Rust toolchain supporting edition 2024, Python 3, and no network. Source fixtures are under rust/rec_microphysics/data and the two test inputs named below. Set CARGO_TARGET_DIR to an absolute build directory. Relative paths below assume a fresh output directory is separate from versioned evidence.

```bash
set -eu
export CARGO_TARGET_DIR="$(mktemp -d)"
manifest=rust/rec_microphysics/Cargo.toml
research=research/rec_thermal_twopath_20261202
out="$(mktemp -d)"
cargo build --release --locked --offline --manifest-path "$manifest" --example rec_thermal_twopath --example rec_autonomous
cargo test --release --locked --offline --manifest-path "$manifest" --lib --tests --no-fail-fast
bin="$CARGO_TARGET_DIR/release/examples/rec_thermal_twopath"
"$bin" angle > "$out/angles.csv"
"$bin" interpolate > "$out/interpolation20.csv"
for n in 20 32 40 48; do "$bin" atom "$n" 128 > "$out/atom_${n}_128.csv"; done
for q in 64 192; do "$bin" atom 48 "$q" > "$out/atom_48_${q}.csv"; done
"$CARGO_TARGET_DIR/release/examples/rec_autonomous" reference > "$out/baseline.csv"
"$CARGO_TARGET_DIR/release/examples/rec_autonomous" finite .034 1134 16 561 20 16 > "$out/finite20_561.csv"
for f in "$out"/*.csv; do cmp "$f" "$research/$(basename "$f")"; done
python3 "$research/probe.py"
python3 "$research/analyze.py" --full
```

Exact equality tests specify the original machine and build. On a different platform compare physical error and invariants numerically. The local graph run took several minutes. All data and replays here concern a fixed H-only transfer problem or specified native recombination trajectory with prescribed geometry; neither covers dynamical Einstein feedback. The atomic return field is a total over channels and is repeated for clarity of the row data. The 281 reference, 48-shell frozen probe and native fixture reference are under research/rec_autonomous_rust_20261202. The full test suite also uses research/r116_species_thermal/HEI_C_FIXTURE.tsv and research/rec_r3o_grid_frontiers_20261019/reused_h_trace_001/producer_inputs/independent_integer_z_history.csv.
