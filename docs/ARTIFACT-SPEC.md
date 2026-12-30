# `dens.project.v1`: Explanation Project Artifact Specification

**Schema version:** `dens.project.v1`  
**Analysis receipt version:** `dens.analysis.v1`  
**Status:** Implemented research specification (compatible with existing `dens` D/U/M/Q cases)

## 1. Purpose and design principles

An explanation project in `dens` is a **versioned, portable, deterministic artifact** that represents:
- the immutable sources being analysed,
- a grounded domain model of what is so (**U**), including typed witnesses and rival accounts,
- declared audiences, frozen questions (**Q**), and authorial objectives,
- one or more alternative renderings of that material — each with stable clause/EDU identifiers, spans and timecodes, eRST discourse graphs (**D**), correspondence mappings (**M**), explicit disclosure orderings, and optional cross-scene links,
- an append-only provenance ledger recording where every annotation came from, and
- versioned extension slots so independent mathematical investigations can attach new semantic annotations and evaluators without changing the core format.

Five invariants govern the format:

1. **Three things stay apart.**
   - **Discourse (`renderings[*].discourse`, D):** what the text presents as connected, using GUM v11 eRST labels unchanged. Never contains truth judgements or domain verdicts.
   - **Domain knowledge (`domain`, U):** what is established about the subject, using `dens` U relation types (`entails`, `evidences`, `causes`, `mechanism`, `history`, `constrains`, `enables`, `motivates`, `counterfactual`, `contrasts`, `cooccurs`), evidence anchors, typed witnesses, and rivals. Never contains eRST labels.
   - **Reader state (`K(t)` / `Γ(t)`):** what a declared audience could derive or access at each point in a rendering. Reader state is **never stored inside a project artifact**; it is computed deterministically by a registered `EffectSemantics` evaluator and emitted separately in `dens.analysis.v1` (`"derived": true`).
2. **Foundation, not replacement.** Every existing `cases/` D/U/M/Q folder (single-version or multi-version parent folder) and `series/` sequence inventory migrates losslessly into `dens.project.v1` and exports back to the legacy directory layout with verified round-trip fidelity.
3. **Partial and uncertain annotations are first-class.** Every layer carries an explicit completeness/status state (`unannotated`, `machine_draft`, `draft`, `partial`, `complete`, `adjudicated`). Claims, relations, discourse edges, correspondence entries, and cross-scene links support explicit uncertainty (`certain`, `tentative`, `ambiguous`, `indeterminate`, `unassessed`), alternative readings (`alternatives`), and `null`/absent optional fields. The validator checks whatever is present without forcing annotators to invent missing timestamps, evidence, or judgements.
4. **Protected source material stays private.** When `project.rights.status == "protected"` (or a rendering/source is protected), public artifacts MUST set `text_policy: "withheld"` and MUST NOT contain unit `text`, signal `text`, or strings quoting the protected source. Public artifacts retain only IDs, spans, timecodes, word counts, SHA-256 hashes, structural graphs, domain accounts, mappings, cross-scene links, and provenance. Full text lives solely in a private sidecar inside `qu-reeds/dens-corpus` and is hydrated locally on demand with SHA-256 verification.
5. **Annotated evidence vs derived quantities.** A `dens.project.v1` file holds only source references and annotated records. Verdicts on U-mapped links are never recorded in `correspondence`; they are computed from `D`, `U`, and `M`. Derived profiles, timelines, leverage sets, bridges, rendering diffs, and effect traces live only in `dens.analysis.v1` receipts. Neither format defines a universal density score or claims empirical human comprehension.

---

## 2. Top-level structure (`dens.project.v1`)

```json
{
  "schema_version": "dens.project.v1",
  "project": { ... },
  "sources": [ ... ],
  "domain": { ... },
  "audiences": [ ... ],
  "objectives": { ... },
  "renderings": [ ... ],
  "provenance": [ ... ],
  "extensions": { }
}
```

### 2.1 `project`

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | string | yes | Stable project identifier (e.g. `mibz2-post9`, `bp3-s01e05`). |
| `title` | string | yes | Human-readable project title. |
| `description` | string | no | Scope and subject summary. |
| `rights` | object | yes | `{"status": "public"|"protected", "text_policy": "inline"|"withheld", "notice": str|null}`. |
| `tags` | list[string] | no | Free-form classification tags. |
| `extensions` | object | no | Namespaced project-level extension data. |

### 2.2 `sources` (immutable source references)

Each entry pins an external or local input by cryptographic hash and locator so downstream annotations can be verified without copying protected text:

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | string | yes | Unique source identifier within the project. |
| `kind` | string | yes | One of `git_file`, `subtitle_srt`, `scene_notes`, `prose_file`, `paper`, `code`, `witness_script`, `transcript`, `url`, `other`. |
| `rights` | string | yes | `"public"` or `"protected"`. |
| `repo` | string\|null | no | Repository slug (e.g. `lmmx/mibz2`, `qu-reeds/dens-corpus`). |
| `commit` | string\|null | no | Exact Git commit SHA pinning the source version. |
| `path` | string\|null | no | File path within the repo or workspace. |
| `uri` | string\|null | no | Canonical URL or DOI when not in a Git repo. |
| `sha256` | string\|null | no | SHA-256 hex digest of the exact source bytes (recommended whenever accessible). |
| `language` | string\|null | no | BCP-47 tag (e.g. `"en"`). |
| `edition` | string\|null | no | Source edition / release identifier. |
| `variant` | string\|null | no | Accessibility or encoding variant (e.g. `"BBC iPlayer non-SDH"`). |
| `locator` | object | no | Arbitrary immutable sub-locators (`lines`, `message`, `t_start`, `t_end`, `cue_range`, `wording`). |
| `notes` | string\|null | no | Known limitations or acquisition caveats. |
| `extensions` | object | no | Extension slot. |

### 2.3 `domain` (grounded propositions, inferential dependencies, rivals, evidence, typed witnesses)

`domain` extends `dens` `U.json` without changing its core semantics:

- `completeness`: `"unannotated" | "draft" | "partial" | "complete" | "adjudicated"`
- `claims[]`:
  - `id` (unique across `claims`, `relations`, `rivals`, `evidence`, `witnesses`)
  - `gloss` (non-empty proposition statement)
  - `kind`: `"fact" | "observation" | "derived" | "assumption"` (default `"fact"`)
  - `status`: one of `I.STATUS` (`verified`, `supported`, `modelled`, `conditional`, `hypothesis`, `unsupported`, `contradicted`)
  - `uncertainty`: `"certain" | "tentative" | "ambiguous" | "indeterminate" | "unassessed"` (default `"certain"`)
  - `conditions`: string\|null (optional qualification; also supported on `supported` claims such as Wend's `c_all`)
  - `evidence`: list of `evidence[*].id` (required when `status in I.NEEDS_EVIDENCE`, except explicit partial-draft waivers)
  - `witnesses`: list of `witnesses[*].id` (optional links to typed witnesses)
  - `note`: string\|null
  - `provenance_refs`: list of `provenance[*].id`
  - `extensions`: object
- `relations[]`:
  - `id`, `type` (`I.U_TYPES` — guaranteed disjoint from eRST labels), `premises` (non-empty list of claim IDs), `conclusion` (claim ID), `status` (`I.STATUS`), `uncertainty`, `conditions` (required when `status == "conditional"`), `gloss`, `evidence`, `witnesses`, `note`, `provenance_refs`, `extensions`
  - *Extension hook:* `extensions.witness_premises` may store witness-premise requirements (`WReq` records) for the inferential-capability investigation without modifying the core relation schema.
- `rivals[]`:
  - `id`, `gloss`, `excluded_by` (list of conjunctions of claim IDs), `note`, `provenance_refs`, `extensions`
- `evidence[]`:
  - `id`, `kind` (`run`, `code`, `proof`, `paper`, `document`, `broadcast`, `observation`, `stress`, `other`), `source_ref` (optional ref into `sources`), `source`, `anchor`, `supports`, `limits`, `extensions`
- `witnesses[]` (**typed witnesses**):
  - `id` (unique ID)
  - `kind`: `"executable_check" | "proof" | "derivation" | "empirical_source" | "countermodel" | "example_partition"`
  - `status`: one of `I.STATUS`
  - `title`: string
  - `source_ref`: optional `sources[*].id`
  - `evidence`: list of `evidence[*].id`
  - `supports_u`: list of U claim/relation IDs supported by this witness
  - `refutes_u`: list of U claim/relation IDs contradicted/refuted by this witness (e.g. a countermodel witness for `X_enable`)
  - `scope`: list of scope/assumption identifiers (compatible with PR #3 scoped certificates)
  - `conditions`: string\|null
  - `checks`: dict[str, bool] (machine-verifiable boolean checks, e.g. from `witness.json`)
  - `facts`: dict (structured witness payload, e.g. reconstructed rows/counts/partitions)
  - `command`: string\|null (reproducible execution command)
  - `provenance_refs`: list of `provenance[*].id`
  - `extensions`: object
- `audit_trail`: `{"gap_pass": [...], "review_pass": [...]}` (losslessly preserving `U.json`'s pass logs)
- `extensions`: object

### 2.4 `audiences` and `objectives`

- `audiences[]`:
  - `id`, `description`, `claims` (list of claim IDs), `relations` (list of relation IDs), `extensions`
- `objectives`:
  - `frozen_at`: string\|null (timestamp/note recording when `Q` was frozen before mapping)
  - `questions[]` (**Q**): `id`, `text`, `kind` (`what` | `why` | `transfer` | `limit` | `other`), `audience_ref` (optional), `goal` (list of U IDs or alternative lists `[["R1", "R2"]]`), `wrong` (list of `unsupported`/`contradicted` U IDs), `answer`, `lure`, `extensions`
  - `authorial[]` (**first-class authorial objectives** for future workbench & explanation compiler):
    - `id`, `kind`, `description`, `audience_ref`, `targets`, `mode` (`"charitable" | "strict"`), `min_retro_lag` (optional float), `priority` (`"required" | "preferred"`), `extensions`
    - Supported `kind` values:
      - `answer_question`: every named question in `targets.questions` must be `licensed`.
      - `explain_known`: every named claim in `targets.claims` must be accounted for by an explanatory relation (supporting the "how true" phenomenon even when the claim is already accepted).
      - `distinguish_rivals`: every named rival in `targets.rivals` must be excluded by the end of the rendering.
      - `preserve_capability`: every named question/claim/relation must survive across rendering revisions (checked by rendering diff).
      - `delayed_reveal`: named claims must appear first and be explained later with at least `min_retro_lag` units/seconds lag.
      - `qualify_scope`: named conditional/modelled relations must not be presented unhedged (`overstated`).
      - `avoid_misleading`: none of `targets.forbid` (or any question `wrong` lure) may become apparent/disclosed, and counterfeit link count on targeted elements must be zero.

### 2.5 `renderings` (alternative renderings, scenes, units, D, M, disclosure order, cross-scene links)

A project holds one or more named renderings sharing `domain` and `objectives` (for example: 9 drafting revisions of `mibz2-post9`, or a full broadcast episode of `Blue Planet III` plus an alternative disclosure ordering).

Each rendering contains:

1. **Identity and metadata:** `id`, `title`, `medium`, `situation`, `source_ref`, `source_locator`, `default_audience_ref`, `parent_rendering_id` (revision lineage), `rights` (optional override; protected project always forces withheld text).
2. **`scenes[]` (optional structural grouping for multi-scene/multi-post works):**
   - `id`, `title`, `order`, `unit_ids` (ordered unit IDs belonging to the scene), `t_start`, `t_end`, `puzzle_t`, `mechanism_t`, `annotation_depth` (`"full_erst" | "sequence_only" | "units_only" | "partial"`), `metadata` (preserving `series/` fields: `levels`, `tinbergen`, `reveal`, `strength`, `hedged`, `rivals`, `chain`, `note`), `extensions`.
3. **`units[]` (stable clause/EDU and exhibit identifiers, spans, timecodes):**
   - `id`: rendering-local stable ID (e.g. `e1`, `x1`, `e05s14_e001`). Never silently renumbered on incremental edits.
   - `stable_id`: globally stable content-anchored identifier (`<rendering_id>:<id>:<sha256[:8]>` when content hash is known, else `<rendering_id>:<id>`).
   - `ordinal`: 1-based EDU ordinal (`int`) for `kind == "edu"`, or `null` for `exhibit` / `visual_note`.
   - `kind`: `"edu" | "exhibit" | "cue" | "visual_note"`.
   - `scene_id`: optional ref into `scenes[*].id`.
   - `source_ref`: optional ref into `sources[*].id`.
   - `span`: `{"char_start": int|null, "char_end": int|null, "cue_start": int|null, "cue_end": int|null}` (null when not measured; never fabricated).
   - `timecode`: `{"t_start": float|null, "t_end": float|null}` (in seconds from cue boundaries; never interpolated).
   - `word_count`: `int` (non-negative).
   - `sha256`: SHA-256 hex digest of the unit's exact text string.
   - `text`: present **only** when `rights.text_policy == "inline"`; **MUST be omitted** when `text_policy == "withheld"`.
   - `supersedes`: list of prior `stable_id` values when an incremental edit splits, merges, or revises a unit.
   - `extensions`: object.
4. **`discourse` (D — eRST layer):**
   - `status`: `"unannotated" | "machine_draft" | "draft" | "partial" | "complete" | "adjudicated"`.
   - `primary`: optional eRST graph object (`null` if unannotated):
     - `annotator`: string
     - `provenance_ref`: optional ref into `provenance`
     - `scope`: `"rendering" | "per_scene"` (for whole-episode projects where a full eRST tree exists for annotated scenes while other scenes are at sequence/machine-draft granularity)
     - `relations[]`: each has `id`, `rel` (`I.RELATIONS`), `scene_id` (optional), `uncertainty`, `alternatives` (`[{"rel": ..., "why": ...}]`), `extensions`, PLUS:
       - for nucleus-satellite: `nucleus` (`[a, b]` 1-based EDU span within scope), `satellite` (`[c, d]`), and optional `nucleus_units` / `satellite_units` (stable unit IDs!)
       - for multinuclear: `parts` (`[[a, b], ...]`), and optional `parts_units` (`[[uid, ...], ...]`)
     - `secondary[]`: `id`, `rel`, `source` `[a, b]`, `target` `[c, d]`, optional `source_units`/`target_units`, `scene_id`, `uncertainty`, `alternatives`, `extensions`. Enforces all 4 eRST constraints from Zeldes et al. (2025).
     - `signals[]`: `id`, `on` (relation or secondary edge ID), `type`, `subtype` (`I.SIGNALS`), `unit_id` (unit ID), `span` (`{"char_start": int|null, "char_end": int|null}`), `text` (omitted when protected!), `extensions`.
     - `notes[]`: `[{"on": ..., "alt": ..., "why": ...}]` (preserved verbatim from legacy `D.json`).
   - `drafts`: mapping `{annotator_key: <graph object>}` preserving `D.a`, `D.b`, `machine`, or per-scene drafts losslessly!
   - `extensions`: object (e.g. `focus_retrieval` right-frontier parameters).
5. **`correspondence` (M — mapping layer):**
   - `status`: `"unannotated" | "draft" | "partial" | "complete" | "adjudicated"`.
   - `primary`: optional map object (`null` if unannotated):
     - `annotator`, `provenance_ref`, `reviewer_differs` (preserved from legacy `M.json`),
     - `entries[]`: each has `id`, `act` (`I.ACTS`), `unit_ids` (list of unit IDs; corresponds to legacy `at`), `edge_id` (optional D edge ID; corresponds to legacy `edge`), `u_refs` (list of U claim/relation IDs; corresponds to legacy `u`), `hedged` (`bool|null`), `presents` (`list[str]|null`), `verdict` (MUST be `null`/omitted whenever `u_refs` is non-empty; otherwise `"organisational" | "unsupported" | "indeterminate"`), `uncertainty`, `alternatives`, `note`, `extensions`.
     - `graph_binding`: the exact graph the `edge_id`s were written against ([2.6](#26-graph-bindings)).
   - `drafts`: mapping `{annotator_key: <map object>}` preserving `M.a`, `M.b` losslessly!
   - `extensions`: object.
6. **`disclosure` (explicit disclosure order & alternative schedules):**
   - `order`: list of `unit_id`s defining the canonical presentation order (defaults to `[u["id"] for u in units]`).
   - `policy`: `"charitable" | "strict"` (default evaluation policy for this rendering; analyses always report both when applicable).
   - `custom_schedules`: dict `{schedule_name: [unit_id, ...]}` allowing deterministic comparison of alternative disclosure orders over the same units without re-annotating or calling an LLM!
   - `extensions`: object.
7. **`cross_links[]` (cross-scene / cross-post explanatory and rhetorical links):**
   - `id`, `kind` (`"instantiation" | "callback" | "premise_setup" | "contrast" | "elaboration" | "escalation" | "reinterpretation"`), `from_scene`, `to_scene`, `from_units`, `to_units`, `u_refs` (U elements connected across scenes), `signal_basis` (`"explicit_dm" | "lexical_repetition" | "thematic_callback" | "visual_contrast" | "unstated"`), `uncertainty`, `note`, `provenance_ref`, `extensions`.

### 2.6 Graph bindings

Two annotators number their edges independently, so an edge ID can exist in both graphs and name different edges. Every map therefore records the graph it was written against:

```json
"graph_binding": {
  "graph": "primary", "digest": "dens.graph.v1", "sha256": "…",
  "edges": {"r32": {"rel": "explanation-evidence", "nucleus": [34, 34], "satellite": [35, 37], "nucleus_units": ["e34"], "satellite_units": ["e35", "e36", "e37"]}}
}
```

- **What the digest covers.** `dens.graph.v1` hashes every edge's ID, label, spans, unit IDs and scene, and every signal's ID, edge, type, unit and offsets. It leaves out signal text, notes, alternatives, uncertainty and the annotator's name, so redaction and hydration keep a binding. It isn't the digest of a case folder's `D.json`, which includes notes. It doesn't cover the wording of units: after `edit_unit_text`, re-read the entries at that unit.
- **Validation and analysis refuse a mismatch,** even when every ID resolves. The error names the map and both digests. A primary map is always read with the primary graph.
- **Unbound maps.** A map with edge references needs a binding. A draft may instead say `{"unbound": true}`. It then validates and can't be analysed.
- **Nothing refreshes a binding.** After `set_discourse`, the same update needs `rebind_correspondence` for each map on that graph. It compares every referenced edge with the recorded one. An edge that changed must be listed in `accept_changed`. The move is kept in `graph_binding.rebound` and in the update's provenance.
- **Adding a unit** moves every position after it. The same update has to replace each graph of that rendering, drafts included, and rebind each map. There is no operation that removes a unit. For anything larger than a reworded sentence, add a new rendering.
- **Edges need unit IDs.** A bound map can't use an edge that gives positions alone, since moving a unit would change it unseen.
- **`set_correspondence`** takes `graph`, the name of the graph the map was written against. With `mode: "merge"`, new entries that name an edge need it too, and the map they join must be bound already. Replacing a bound map by one on another graph is checked like a rebinding.
- **Migration** uses the digest a map file records under `graph` (written by `dens bind` and by export), and refuses one that matches no graph in the folder. Without a record, `M.json` is bound to `D.json`. An annotator's map is bound to `D.json` only if the edges it uses are the same in that annotator's own graph. Otherwise it stays an unbound draft.
- **Receipts** list each graph read in `graphs`, with its role and digest and the map bound to it. `--opt annotator=b` reads `b`'s graph with `b`'s map, and `--opt map_annotator=b` reads `b`'s map with the primary graph. The binding decides which of the two is allowed.

### 2.7 `provenance` (annotation and pipeline audit ledger)

Append-only list of provenance records. Research provenance names models, parsers, runbooks, and blinded inputs; it is strictly distinct from Git authorship.

| Field | Type | Description |
|---|---|---|
| `id` | string | Unique provenance record ID. |
| `stage` | string | `ingest`, `segment`, `machine_draft`, `discourse`, `ground`, `map`, `review`, `adjudicate`, `cross_link`, `migrate`, `update`, `redact`, `hydrate`. |
| `timestamp` | string | ISO-8601 UTC timestamp (or deterministic migration tag). |
| `actor` | object | `{"kind": "human"|"model"|"parser"|"tool"|"adjudicated", "id": str, "model": str|null, "tool": str|null}`. |
| `protocol` | object | `{"name": str, "version": str, "blind_to": list[str]}`. |
| `inputs` | list[object] | `[{"ref": str, "sha256": str|null}]`. |
| `target` | object | `{"rendering_id": str|null, "scene_id": str|null, "layer": str}`. |
| `agreement` | object\|null | Optional pre-adjudication agreement metrics (`dens.agree` output). |
| `metrics` | object\|null | Optional resource usage (`elapsed_ms`, `peak_rss_kb`, `unit_count`). |
| `notes` | string\|null | Adjudication rationale, change summary, or caveats. |

---

## 3. Canonical serialization and content digest

`dens.artifact.canonical_dumps(obj)` produces deterministic, diff-friendly canonical JSON:
- Dictionary keys are sorted recursively (`sort_keys=True`), while semantic lists (`units`, `scenes`, `disclosure.order`, `provenance`, `relations`, `entries`) preserve their declared order.
- UTF-8 encoding (`ensure_ascii=False`), 2-space indentation, LF line endings (`\n`), single trailing newline.
- `canonical_hash(obj)` computes `sha256` over compact canonical JSON (`sort_keys=True`, `separators=(",", ":")`, `ensure_ascii=False`). Two serializations with identical semantic content always yield the exact same digest regardless of input key ordering or whitespace.

---

## 4. Extensibility for independent effect semantics

`dens.semantics` defines the `EffectSemantics` interface:

```python
class EffectSemantics(Protocol):
    id: str
    version: str
    description: str

    def evaluate(
        self,
        project: dict,
        rendering_id: str,
        *,
        audience_id: str | None = None,
        schedule: str | None = None,
        options: dict | None = None,
    ) -> dict: ...
```

- Built-in evaluators:
  - `closure.v1`: reproduces `dens.disclose.timeline`, `audit`, `measures.profile`, `leverage`, `bridges`, strict vs charitable readings, lure/misleading evaluation (`wrong` answers and counterfeit verdicts), objective evaluation, and cross-scene reach metrics.
  - `scoped-witness.v1`: evaluates scoped evidence, explicit assumptions (`--opt assume=all` or specific scoped IDs), height-bounded derivations (`--opt budget=N`), witness gain at fixed accepted facts ("how true"), and blocked-certificate diagnostics compatible with PR #3 without duplicating Lean proofs. Following PR #3's witness-accessibility layer, `scoped-witness.v1` classifies each question as `licensed` or `open` over accessible scoped certificates and does not evaluate `wrong` lures (use `closure.v1` for lure/misleading checks). Pass `--opt include_trace=false` for compact summary receipts without per-unit frame traces.
- Independent research lines plug in without changing `dens.project.v1`:
  - **Inferential capability (`research/witness-premises`):** attaches witness-premise requirements (`WReq`) under `domain.relations[*].extensions["witness_premises"]` and registers a semantics evaluator reading those extension records plus core `domain`/`correspondence`.
  - **Discourse accessibility (`research/focus-retrieval`):** attaches bounded-focus/retrieval parameters under `renderings[*].extensions["focus_retrieval"]` (or passes them in `options`) and reads core `discourse` eRST trees/secondary edges plus `disclosure.order` and `correspondence`.

---

## 5. Derived analysis receipts (`dens.analysis.v1`)

Every post-annotation evaluation or comparison produces a separate JSON receipt with:
- `"schema_version": "dens.analysis.v1"`
- `"derived": true`
- `"project_id"`, `"project_digest"` (canonical SHA-256 of the input project artifact)
- `"semantics": {"id": ..., "version": ..., "options": ...}`
- `"graphs"`: each discourse graph read, with its role and digest ([2.6](#26-graph-bindings))
- `"not_honoured"`: present when the project carries a witness requirement that this evaluator ignores
- `"annotated_evidence"`: counts and provenance pointers of the annotated inputs (never conflated with computed outputs)
- `"derived_quantities"`: computed timelines, link verdicts, question states, objective checks, leverage, bridges, cross-scene lags, or rendering diffs
- `"epistemic_limits"`: explicit reminder that results are relative to the declared domain model, audience, and objectives; no universal density score or human comprehension claim is implied.
