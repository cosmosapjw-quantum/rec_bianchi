# Reproduce

Commit/branch stage identity: STAGE_RECEIPTS_THROUGH_C9.tsv plus C10 receipt in local backup index.
```sh
cargo test --offline --locked --release --manifest-path rust/rec_microphysics/Cargo.toml --test rec_integrated_research
cargo check --offline --locked --release --manifest-path rust/rec_microphysics/Cargo.toml --examples
```
C7_NUMERIC.json, C8_NUMERIC.json and C9_AUDIT.json summarize actual raw evidence. Original acceptance and next obligation: ORIGINAL_DAG_DELTA.json. Python analysis/native graph commands use the original source-bound workstation worktrees and recorded data. Restore the branch/worktree at its recorded path to reproduce these commands; donor paths and raw locators are explicit, no claim of all-Python-native self-contained replay in the compact Git checkout.

Run native_prepare.py .034 and .044, then native_prepare.py .034 --n 2268 (actual earlier source and graph support from donor). Raw complete native archives are local in native_raw; archive_native.py records exact SHA and published snapshots. Run adaptive_line with 1, .25, .0625; rec_line 20 140 .05 1280 8 and 2560. refine_analysis.py and audit.py compare outputs; the Rust reduced line is a separate diagnostic.
