# Reproducible Explanation Project Examples (`dens.project.v1`)

This directory contains runnable, validated `dens.project.v1` artifacts and deterministic `dens.analysis.v1` receipts demonstrating the format and executable pipeline at two scales:

1. **Short-form revision sequence — [`mibz2-post9/`](mibz2-post9/project.json)** (and [`mibz2-time/`](mibz2-time/project.json)):
   - Nine successive renderings of mibz2 Post 9 (`v050` through `posted-with-film`, 53 units total) sharing one grounded domain account (`U`: 23 claims, 11 relations, 2 rivals, 9 evidence records), an executable typed witness (`witness.py` / `witness.json`), 10 frozen questions (`Q`), and 4 authorial objectives (including `avoid_misleading` and `preserve_capability`).
   - Preserves all dual-annotator `D.a`/`D.b` and `M.a`/`M.b` drafts alongside adjudicated graphs.
   - Reproduces the full revision trajectory (`v053` false "so" → `v062` warranted "so" → `posted-with-film` film exhibit restoring `q_hop`) deterministically with zero LLM calls (`sequence_comparison.json`, `diff_v053_to_v062.json`, `diff_v062_to_posted.json`).
   - Re-runs the end-to-end executable pipeline on `v062` raw prose (16 persisted validated stages in ~92 ms) and verifies exact parity with the migrated analysis (`benchmark.json`).

2. **Full-episode timed documentary — [`bp3-s01e05/`](bp3-s01e05/project.json)** (Blue Planet III S01E05, *"The Deep"*, 59m 48s):
   - All **22 scenes** (`e05s01`–`e05s22`, **429 timed units**) ingested from `s01e05.en.srt` inside the private corpus (`qu-reeds/dens-corpus`).
   - Scene `e05s14` (Pacific white skate nursery, 44 EDUs) carries full dual-annotated, adjudicated eRST (`D.a`, `D.b`, `D`), literature-grounded domain model (`U`), dual correspondence (`M.a`, `M.b`, `M`), typed empirical witness, and frozen questions (`Q`).
   - Episode-level framing claims/relations across the remaining scenes are sourced from the dual-annotated sequence inventories (`series/blue-planet-iii/s01e05.{a,b}.json`) and explicitly marked `status: "hypothesis"` / `uncertainty: "tentative"` where not grounded in primary papers.
   - Connects the 60-minute episode via **11 explicit cross-scene links** (`xl_vert_to_argonaut` through `xl_habitats_to_mining`, including the 40+ minute argonaut-to-behind-the-scenes callback and Du Preez's seabed rule instantiations) and compares two disclosure schedules (`order` vs `rule_deferred`) deterministically with zero LLM calls (`schedule_comparison.json`).
   - **Privacy confinement:** All protected subtitle text, signal words, pipeline packets, and the private text sidecar live strictly under `$DENS_CORPUS/projects/bp3-s01e05/`. Public `projects/bp3-s01e05/project.json` has `text_policy: "withheld"`, 0 text fields, and 0 `dens leakcheck` hits, yet supports full deterministic validation, `.rs4` export, `closure.v1` and `scoped-witness.v1` analysis, and schedule comparison without `dens-corpus`.

## Reproduce

```bash
# Validate every public artifact (works without dens-corpus)
dens project validate projects/mibz2-post9/project.json --strict
dens project validate projects/mibz2-time/project.json --strict
dens project validate projects/bp3-s01e05/project.json

# Deterministic rendering and schedule comparisons (zero LLM calls)
dens project sequence projects/mibz2-post9/project.json
dens project compare projects/mibz2-post9/project.json v053 v062
dens project compare projects/bp3-s01e05/project.json broadcast broadcast --schedule-a order --schedule-b rule_deferred

# Evaluate under PR #3-compatible scoped witness semantics
dens project analyze projects/mibz2-post9/project.json --rendering v062 --semantics scoped-witness.v1 --opt assume=all
dens project analyze projects/bp3-s01e05/project.json --rendering broadcast --semantics scoped-witness.v1 --opt assume=all

# Export per-scene eRST to rstWeb (.rs4)
dens project rs4 projects/bp3-s01e05/project.json --rendering broadcast --scene e05s14 > /tmp/skate.rs4

# Rebuild everything from sources (requires DENS_CORPUS for bp3-s01e05; pass --skip-bp3 without it)
python3 projects/build_examples.py --corpus ../dens-corpus
DENS_CORPUS=../dens-corpus dens leakcheck . --allow corpus/leak-allow.json
```
