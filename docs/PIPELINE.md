# Executable Annotation Pipeline (`dens pipeline`)

This document specifies the repeatable pipeline from raw prose or timed subtitles into a validated `dens.project.v1` artifact and deterministic `dens.analysis.v1` analysis receipts.

## 1. Division of labour: machine parsing vs semantic judgement

Empirical evaluation in [`docs/PARSERS.md`](PARSERS.md) determines where automatic tools are justified and where an explicit human/LLM annotation protocol is required:

| Stage | Task | Method | Justification & limits |
|---|---|---|---|
| **0. Ingest** | Source hashing, SRT cue extraction, prose parsing, scene slicing | **Deterministic code** (`dens.ingest`) | Exact cue timestamps and verbatim character spans; never interpolates timecodes. |
| **1. Segment** | EDU boundary proposal + verification | **Machine draft + verified human/LLM edit** | Rule segmenter achieves 0.89 precision / 0.44 recall on GUM; any edited segmentation is verified verbatim against source bytes before acceptance. |
| **2. Machine draft** | Candidate discourse markers (DMs) & optional primary RST tree | **Deterministic lexicon (`dens.signals`) + optional `isanlp_rst`** | Connective lexicon achieves 0.90 F1 on GUM test (justified as non-binding hints). `isanlp_rst` gets 0.52 overall F1 and misses ~63% of causal / ~68% of explanation relations; emitted strictly as `status: "machine_draft"`, never promoted automatically. |
| **3a. Discourse (D)** | Full eRST tree, secondary edges, all 9 signal classes | **Repeatable blind packet protocol** (`runbook/discourse.md`) | Two independent annotators, validated by `erst.check` + signal alignment, scored with `dens.agree` before adjudication. |
| **3b. Grounding (U, Q, witnesses)** | Grounded claims, typed U relations, evidence, executable witnesses, frozen Q & objectives | **Source-grounded protocol** (`runbook/ground.md`) | Blind to D; the text under study is never evidence for its own claims. Executable checks (`witness.py`) recorded as typed witnesses. |
| **3c. Correspondence (M) & cross-links** | Linking units/edges to U, gap pass, blind review, cross-scene links | **Repeatable packet protocol** (`runbook/map.md`, `runbook/review.md`) | Verdicts never recorded by annotators; computed deterministically from U. Agreement recorded before adjudication. |
| **4. Assembly & analysis** | Canonical project assembly, redaction, validation, rendering comparison, semantics evaluation | **100% deterministic code** | Zero LLM calls. Reproducible from persisted artifacts alone. |

## 2. Persisted workspace layout

Every pipeline run persists and validates every intermediate output inside a structured workspace directory:

```text
<workspace>/
  manifest.json                  # Stage ledger: hashes, timestamps, status, elapsed_ms, peak_rss_kb
  stages/
    00_ingest.json               # Immutable source refs, raw cues/lines, scene slices
    01_units.json                # Stable unit IDs, spans, timecodes, word counts, sha256
    02_machine_draft.json        # Candidate DMs (dens.signals) + optional parser tree draft
    03_discourse_packet.md       # Self-contained blind eRST prompt (private if protected!)
    03_discourse.<ann>.json      # Validated annotator D submission(s)
    03_discourse.adjudicated.json
    04_domain.json               # Validated U, typed witnesses, audiences, frozen Q & objectives
    05_map_packet.md             # Self-contained mapping prompt (private if protected!)
    05_map.<ann>.json            # Validated annotator M submission(s)
    05_map.adjudicated.json
    05_cross_links.json          # Optional validated cross-scene / cross-post links
    06_project.json              # Full assembled dens.project.v1 (private if protected)
    07_analysis.json             # Deterministic dens.analysis.v1 receipt
```

**Protected-text rule:** For protected sources (e.g. Blue Planet III subtitles), `<workspace>` MUST live inside the private corpus (`$DENS_CORPUS/projects/<id>/`). Only the redacted public artifact emitted by `dens project redact` (and its text-free `dens.analysis.v1` receipt) enters the public repository, verified with `dens leakcheck`.

## 3. Repeatable LLM / human annotation protocol

1. **Generate a blind packet:** `dens pipeline packet <workspace> --stage discourse` (or `map`, `review`). The packet embeds the exact runbook rules, numbered units, and (when requested for `discourse`) candidate DMs labelled explicitly as non-binding statistical hints.
2. **Run in a fresh, isolated session:** Give the annotator *only* the packet file. Do not disclose the hypothesis, U (during `discourse`), or the other annotator's file.
3. **Validate and repair:** Submit the returned bare JSON to `dens pipeline ingest <workspace> --stage discourse --annotator a --input D.a.json --actor-kind model --model <model-id>`. The command validates all eRST constraints and signal spans immediately; invalid files are rejected with exact diagnostics for a repair loop without modifying prior stages.
   A map is bound to the graph in its packet, or to the one named with `--graph ANNOTATOR`. If that graph has changed since the packet, or nothing says which graph it was, the map is refused. Once packets have shown two versions of a graph, say which one with `--graph`. With scenes, the graph is all annotated scenes together, so annotating another scene means submitting the map again. Submitting a map again after its graph changed needs `--accept-changed EDGE …` for each mapped edge that now says something else ([bindings](ARTIFACT-SPEC.md#26-graph-bindings)).
4. **Score agreement before adjudication:** When two annotators submit `a` and `b`, `dens pipeline agree <workspace> --stage discourse` computes mutual Parseval F1, signal F1, and disagreements (or Cohen's kappa for `map`) and records them in `manifest.json` and project `provenance`.
5. **Adjudicate and assemble:** `dens pipeline assemble <workspace> --out project.json` builds the canonical `dens.project.v1` artifact, validates it, and attaches the full provenance ledger (excluding volatile runtime timing/RSS from the canonical project artifact so identical runs yield identical digests).
6. **Deterministic analysis:** `dens pipeline analyze <workspace>` (or `dens project analyze` / `dens project compare`) runs all post-annotation computations deterministically with zero LLM calls and records resource usage in workspace `manifest.json`.

## 4. Incremental updates

After a project artifact exists, subsequent edits do not require re-running earlier stages:
- `dens project update` applies validated incremental patches (adding a rendering, updating one scene's D/M layer, adding a claim/relation/witness/cross-link, editing a unit with `supersedes` lineage, or adding an authorial objective), recomputes canonical hashes, appends a provenance record, and re-validates. A change to a graph is refused until the same update moves its maps with `rebind_correspondence`.
- `dens project compare` compares any two renderings or disclosure schedules inside the project deterministically without another LLM call.
