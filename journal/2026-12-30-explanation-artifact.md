# A versioned, portable artifact for explanation projects

**Date:** 30 December 2026  
**Status:** exploratory (implemented schema, library/CLI, executable pipeline and two-scale examples; no empirical claim about human comprehension).  
**Preceding entry:** [Which example should I show? An explanation workbench and interactive Wend demonstration](2026-12-30-chatgpt-explanation-workbench/README.md).

## 1. What changed

Earlier pilot work stored each case as a loose directory of JSON files (`case.json`, `D.json`, `U.json`, `M.json`, `Q.json`, `audience.json`, `witness.json`) with parent-directory inheritance for multi-version passages and a separate `series/` schema for whole documentary episodes. That layout proved the core separation between discourse (`D`) and grounded domain structure (`U`), but left four gaps for both ongoing mathematical work and future authoring tools:

1. **No single versioned, content-addressable artifact** binding immutable source references, stable clause/EDU identifiers, spans/timecodes, multi-annotator eRST drafts, typed witnesses, disclosure schedules, alternative renderings, cross-scene links, authorial objectives and provenance.
2. **No uniform extension boundary** allowing independent mathematical investigations (`research/witness-premises` and `research/focus-retrieval`) to supply new effect semantics without altering the core data format or copying case loaders.
3. **No persisted, stage-validated annotation pipeline** bridging raw prose or timed subtitles into the structured artifact with explicit separation between justified machine parsing (`dens.signals`, optional `isanlp_rst`) and the repeatable blind LLM/human annotation protocol.
4. **No full-episode artifact with cross-scene links** uniting a whole Blue Planet III episode's timed units and sequence structure with a fully adjudicated eRST/U/M/Q scene while keeping protected text confined to `qu-reeds/dens-corpus`.

This branch (`research/explanation-artifact`) implements `dens.project.v1` ([`docs/ARTIFACT-SPEC.md`](../docs/ARTIFACT-SPEC.md)), the executable staged pipeline ([`docs/PIPELINE.md`](../docs/PIPELINE.md)), the library and CLI (`src/dens/artifact.py`, `src/dens/semantics.py`, `src/dens/pipeline.py`, `src/dens/cli.py`), and reproducible example projects at both scales ([`projects/README.md`](../projects/README.md)).

## 2. Architecture and invariants

- **Strict three-way separation.** Discourse (`renderings[*].discourse`, GUM v11 eRST labels), domain knowledge (`domain`, `dens` U types + typed witnesses + rivals), and reader state (`K(t)`/`Γ(t)`) never mix. Reader state is never stored in `dens.project.v1`; it is computed deterministically by a registered `EffectSemantics` plugin and emitted separately as `dens.analysis.v1` (`"derived": true`).
- **Foundation, not replacement.** Every existing committed case directory (`cases/mibz2-post9`, `cases/mibz2-time`, `cases/wend-catch` including `built`/`built2`, `cases/bp3-e05-skate`, `cases/bp3-e01-clownfish`, `cases/bp3-e03-eelpout` — 19 renderings total) migrates losslessly to `dens.project.v1` and exports back to the legacy layout with verified profile and validation parity (measured via `pytest tests/test_artifact.py`).
- **Partial and uncertain annotations.** Every layer declares an explicit completeness state (`unannotated`, `machine_draft`, `draft`, `partial`, `complete`, `adjudicated`), and claims/relations/edges/mappings/cross-links carry explicit `uncertainty` (`certain`, `tentative`, `ambiguous`, `indeterminate`, `unassessed`) and `alternatives`. Unverified episode-wide narration links in `bp3-s01e05` are explicitly marked `hypothesis`/`tentative` rather than promoted to supported claims.
- **Pluggable effect semantics.** `dens.semantics` ships `closure.v1` (exact parity with `dens.disclose`/`dens.measures`) and `scoped-witness.v1` (PR #3-compatible scoped evidence, reasoning budgets and `how_true` witness enrichments — reproducing Wend's `e12` `R_same` enrichment at fixed accepted facts). Independent research branches attach namespaced data under `extensions` and register evaluators via `dens.semantics.register(...)` or the `dens.semantics` entry-point group without modifying core validation or serialization.

## 3. Measured observations at both scales

Measured with `python3 projects/build_examples.py --corpus ../dens-corpus` and `DENS_CORPUS=../dens-corpus pytest -q` (Python 3.12, pure stdlib runtime):

1. **Short-form revision sequence (`projects/mibz2-post9/`, 9 renderings, 53 total units):**
   - Canonical artifact: lossless migration of all 9 renderings including `D.a`/`D.b` and `M.a`/`M.b` drafts, legacy review/change metadata, 1 executable typed witness (`witness.py`/`witness.json`), and 4 authorial objectives.
   - Deterministic zero-LLM sequence comparison across all 9 renderings completes in ~251 ms (peak RSS ~26 MB; deduplicated single-pass evaluation per rendering). It isolates `v053`'s counterfeit `X_enable` link (`0/4` objectives, 2 misled questions), its resolution in `v062` (`5` licensed, `0` misled, `0` counterfeit, `2/4` objectives, distinguishing `obj_preserve_hop_reason` as still-unsatisfied from `v053` vs regressed when a prior version passed), and restoration in `posted-with-film` (`6` licensed, `3/4` objectives via exhibit `x1`).
   - Full staged pipeline replay on raw `v062` prose persists and validates 16 intermediate artifacts in ~76 ms and matches the migrated analysis identically.
2. **Complete documentary episode (`projects/bp3-s01e05/`, Blue Planet III S01E05 *"The Deep"*, 59m 48s):**
   - Full-episode timed ingestion + machine DM lexicon scan inside `$DENS_CORPUS/projects/bp3-s01e05/` produces 22 scenes and 429 timed units (112 candidate DMs detected in private corpus, 14 with inferential family priors; 14 persisted pipeline stages in ~366 ms).
   - Scene `e05s14` (44 EDUs) retains full dual-annotated, adjudicated eRST (`scope: "per_scene"`, normalized over its 44 annotated EDUs with `discourse_coverage_ratio: 0.103`, yielding `inferential_per_edu: 0.091` matching standalone `cases/bp3-e05-skate`), literature-grounded `U`, dual `M`, and frozen `Q`; 11 explicit cross-scene links span the episode (median lag ~354 s; up to 40+ minutes for `xl_argonaut_to_bts`).
   - Redacted public artifact (`projects/bp3-s01e05/project.json`) contains 0 `text` fields, zero machine-local paths, and passes `dens leakcheck` with 0 6-gram hits against `dens-corpus`. Re-hydrating against the private sidecar verifies SHA-256 on all 385 non-skate private units. Two consecutive runs of `projects/build_examples.py` produce byte-for-byte identical canonical digests across all three example projects (`mibz2-post9`, `mibz2-time`, `bp3-s01e05`).
   - **Performance finding:** Naively recomputing full timelines per dropped U element in `measures.leverage` took ~21.3 s at 429-unit episode scale. Switching `ClosureSemantics` leverage to exact final-state evaluation (mathematically identical for order-invariant end-state gain) reduced full-episode deterministic analysis (`closure.v1` + `scoped-witness.v1` + `order` vs `rule_deferred` schedule diff) to ~627 ms (~30x speedup, ~35 MB peak RSS).
   - Comparing `order` vs `rule_deferred` (moving Du Preez's prospective seabed rule `e05s10` after `e05s15`) leaves end-state licensing unchanged (`7/11` at default `conditional` threshold) while inverting 3 cross-scene links from forward instantiations to retrospective references (`forward_delta: -3`, `inverted_delta: +3`, with schedule-relative `lag_s: null` so original broadcast timestamps never contradict schedule inversion), with zero LLM calls.

## 4. What this does not establish (limits and open questions)

- **No human comprehension claim.** All derived metrics describe what is on offer under declared U/M/audience models, not what viewers or readers actually learn.
- **No universal density score.** Profiles and diffs remain multi-dimensional vectors of counts, link verdicts, objective checks and cross-scene lags.
- **Episode-wide grounding remains partial by design.** Only `e05s14` is grounded in primary scientific papers; the other 21 scenes' sequence claims are intentionally held at `hypothesis`/`tentative` until primary sources are audited.
- **Machine RST parser not bundled.** `dens pipeline machine` uses the GUM connective lexicon (`dens.signals`, 0.90 F1 on GUM test) by default and invokes `isanlp_rst` only when an external Python interpreter carrying its CC BY-NC weights is explicitly supplied.
- **What would test this further:** plugging `research/witness-premises` and `research/focus-retrieval` directly onto `dens.project.v1` as real `EffectSemantics` plugins, and exercising the schema from an interactive workbench or explanation compiler without needing schema breaking changes.
