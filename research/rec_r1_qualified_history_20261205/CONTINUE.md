# REC.R1 local reproduction and continuation

Start from the published branch research/rec-r1-qualified-history-20261205. Check its remote tip against the campaign receipt. The plan ancestor is 5a9dc51fa18fd85c5642086262cd858ab4a57778. Recovery from the local incremental bundle also requires that ancestor; the retained dossier checkout contains it.

```bash
anchor=/home/cosmosapjw/worktrees/rec-rkte-co-development-20261205
wt=/home/cosmosapjw/worktrees/rec-r1-local-continuation
git -C "$anchor" fetch origin research/rec-r1-qualified-history-20261205
git -C "$anchor" worktree add --detach "$wt" FETCH_HEAD
cd "$wt"
F=research/rec_r3o_grid_frontiers_20261019/reused_h_trace_001/producer_inputs/independent_integer_z_history.csv
R=research/rec_r1_qualified_history_20261205
M=rust/rec_microphysics/Cargo.toml
# On sparse worktrees, include the CSV and the research directory in the current sparse patterns.
if ! test -f "$F"; then git sparse-checkout add --no-cone "/$F"; fi
if ! test -d "$R"; then git sparse-checkout add --no-cone "/$R/"; fi
tmp=$(mktemp -d)
export CARGO_TARGET_DIR="$tmp/build"
sha256sum "$F" | cut -d' ' -f1 | grep -Fx c7c113af50fd49e7937a3bfef15ac2e295fe51cc161e83196bc921e0f02c98ce
cargo test --release --locked --manifest-path "$M" --test r153_saha --test frame --test r1_native_optics
cargo build --release --locked --manifest-path "$M" --bin rec_early_history --bin rec_r1_replay
native="$CARGO_TARGET_DIR/release/rec_r1_replay"
"$CARGO_TARGET_DIR/release/rec_early_history" --history "$F" --z-emit 10000 --columns z > "$tmp/z.tsv" 2> "$tmp/report.json"
"$native" export "$F" "$tmp/z.tsv"
jq -e '.history_provider=="supplied_history" and .prefix_provider=="saha_equilibrium" and .supplied_rows==8001' "$tmp/report.json"
"$native" reference "$F"
"$native" controls
/usr/bin/time -v "$native" bench "$F" 1024 1 15
/usr/bin/time -v "$native" bench "$F" 1024 4 15
```

The separately reviewed R160 format is supported on this branch. Direct updates in `saha.rs` retain the event redshift in the native knot assembly, avoiding a duplicate grid algorithm. A wholly equilibrium interval ends at the requested event; a requested interior supplied endpoint uses linear-in-z interpolation. In both charts a tabulated upper endpoint now returns its exact stored fraction even where subtractive interpolation formerly rounded a tiny stock to zero. Canonical legacy stdout comparisons are byte-for-byte in regression.log. The original owner swap remains PARTIAL_ADVANCE_NOT_ADMITTED, delta zero.

The independent optical calculation is a finite readout of a fixed interpolant under an explicitly supplied positive rate measure. The 950–1250 comparison uses only the named homogeneous reference, its own n_H and H, zero tilt, c in m/s and the Thomson area in m². The method chooses an exact affine cell rule for a declared constant weight, or a bounded adaptive positive Simpson quadrature for a callable weight. A resolved reference and a smooth alias control are reproduced by the commands above. See THEORY.md for the conditional curvature bound, including its assumption that discontinuities are split. The optical postprocessor applies no transition in the underlying evolution equations.

**Local handoff prompt**
Read PLAN-NEXT.md and the BASS DEVELOPMENT-DAG.json with the latest accepted progress. Use the current RUST_RUNTIME.md contract for all subsequent physics, integrators, validation and measurement in Rust. Keep Python confined to the optional front end. Preserve REC.R1's source locks and the original unsolved owner-swap gate. Inspect JOINT.C1 evidence. If the shared history schema is qualified, implement REC.R2's native typed proper-density, composition and clock adapter against that exact schema. If it is pending, proceed with the independently ready REC.R3 atomic-source matching work. Advance one native node at a time. Keep full equations and physical rates fixed while numerical methods respond to error and stiffness. Preserve input, topology and temperature/clock failures. Continue through REC.R4–R8 only as their hard dependencies and original acceptance permit. Publish each stage, retain a verified backup, and remove only reproducible task worktrees. Record actual command, result and unresolved obligations on each branch.

Independent review identified an ambiguous legacy temperature anchor and a legacy knot count that excludes the initial supplied point. The report now labels the radiation anchor T_gamma_emit_K explicitly, adds the actual T_b_emit_K for redshift output (null when temperature is absent from the selected output), the emission provider and exact number of supplied rows. The unequal-temperature clipped-start regression checks these fields.
