# `dens` Artifact Contracts & Branch Coordination

Compact schema reference for constructing, repairing, or migrating `dens` artifacts. Do not duplicate `dens` validation logic—always verify files with `dens check-d` and `dens validate`.

---

## 1. Case Directory Layout (`master`)

Use a shared parent directory when revising or comparing multiple renderings of the same subject:

```text
work/<project>/
  U.json            # shared grounded domain graph
  Q.json            # shared frozen questions
  audience.json     # shared declared audience prior
  witness.py        # optional executable check script
  witness.json      # optional structured output with {"checks": {...}}
  v1/
    edus.txt        # one EDU per line; fenced blocks ``` are exhibits
    case.json       # written by `dens units`; holds units, hashes, optional timecodes
    D.json          # eRST discourse graph (plus D.a.json / D.b.json if dual-annotated)
    M.json          # text-to-U map (plus M.a.json / M.b.json if reviewed)
  v2/
    edus.txt, case.json, D.json, M.json
```

`dens` automatically inherits `U.json`, `Q.json`, and `audience.json` from the parent folder, never `D.json` or `M.json`. This exact structure migrates losslessly to `dens.project.v1` via `dens project migrate`.

---

## 2. File Contracts

### `D.json` — eRST Discourse Graph (`dens check-d <case> <file>`)

```json
{
  "annotator": "model-id (or adjudicated)",
  "relations": [
    {"id": "r1", "rel": "causal-result", "nucleus": [1, 1], "satellite": [2, 2]},
    {"id": "r2", "rel": "joint-list", "parts": [[1, 2], [3, 3]]}
  ],
  "secondary": [
    {"id": "s1", "rel": "causal-cause", "source": [3, 3], "target": [1, 1]}
  ],
  "signals": [
    {"id": "g1", "on": "r1", "type": "dm", "subtype": "dm", "edu": "e2", "text": "so"}
  ],
  "notes": [
    {"on": "r1", "alt": "explanation-justify", "why": "borderline speaker justification"}
  ]
}
```

- Spans `[a, b]` are 1-based inclusive EDU ordinals (exhibits are not EDUs).
- Primary tree: projective (adjacent parts), single root `[1, N]`, each node used once.
- **Nuclear labels** (use `nucleus` + `satellite`): `adversative-antithesis`, `adversative-concession`, `attribution-negative`, `attribution-positive`, `causal-cause`, `causal-result`, `context-background`, `context-circumstance`, `contingency-condition`, `elaboration-additional`, `elaboration-attribute`, `evaluation-comment`, `explanation-evidence`, `explanation-justify`, `explanation-motivation`, `mode-manner`, `mode-means`, `organization-heading`, `organization-phatic`, `organization-preparation`, `purpose-attribute`, `purpose-goal`, `restatement-partial`, `topic-question`, `topic-solutionhood`.
- **Multinuclear labels** (use `parts`, ≥2): `adversative-contrast`, `joint-disjunction`, `joint-list`, `joint-other`, `joint-sequence`, `restatement-repetition`, `same-unit`.
- **Secondary edges** (4 eRST constraints, enforced by `check-d`): must have a licensing signal (`orphan/orphan`, or `syntactic` with `reported_speech`, `relative_clause`, `infinitival_clause`, `present_participial_clause`, `past_participial_clause`, `nominal_modifier`), no duplicate `(source, target)`, `source != target`, both endpoints already exist in the primary tree.
- **Signals:** `text` must match an exact substring of the named `edu`; `orphan` signals belong only on secondary edges.

### `U.json` — Grounded Account (`dens validate <case>`)

```json
{
  "claims": [
    {"id": "count", "gloss": "The counter reads 8.", "kind": "fact", "status": "verified", "evidence": ["run"]}
  ],
  "relations": [
    {"id": "switch", "gloss": "Count 8 turns the lamp on.", "type": "mechanism",
     "premises": ["count"], "conclusion": "lamp", "status": "verified", "evidence": ["run"]}
  ],
  "rivals": [
    {"id": "v1", "gloss": "An external switch lit the lamp.", "excluded_by": [["count"]]}
  ],
  "evidence": [
    {"id": "run", "kind": "code", "source": "examples/lamp/circuit.py", "anchor": "lines 2-4",
     "supports": "count >= 8 sets lit = True.", "limits": "Toy indicator only."}
  ],
  "gap_pass": []
}
```

- **Unique IDs** across `claims`, `relations`, `rivals`, `evidence`.
- **Claim `kind`:** `fact`, `observation`, `derived` (must be derived rather than merely stated in `dens plan`).
- **Relation `type`** (disjoint from eRST):
  - *Explanatory* (can count as `explained` / `retro`): `entails`, `causes`, `mechanism`, `history`, `constrains`, `enables`, `motivates`.
  - *Non-explanatory on their own:* `evidences` (for effect -> cause diagnosis), `counterfactual`, `contrasts`, `cooccurs`.
- **`status`** (strongest to weakest): `verified`, `supported`, `modelled`, `conditional` (must include non-empty `conditions`), `hypothesis`, `unsupported`, `contradicted`. Default warrant threshold is `conditional` (so `hypothesis` does not pass unless `--threshold hypothesis`).
- **Evidence required** for `verified`, `supported`, `modelled`, `conditional`, and `contradicted`.

### `audience.json` and `Q.json` (`dens validate <case>`)

```json
// audience.json
{"id": "reader", "description": "Knows basic Python.", "claims": [], "relations": []}

// Q.json
{
  "questions": [
    {"id": "why", "text": "Why did the lamp light?", "kind": "why",
     "goal": ["switch"], "wrong": [], "answer": "The count of 8 turned it on."}
  ]
}
```

- `goal`: list of U claim/relation IDs; wrap alternatives in a nested list (`[["R1", "R2"]]`).
- `wrong`: every ID listed must have status `unsupported` or `contradicted` in `U.json`.

### `M.json` — Correspondence Map (`dens validate <case>`)

```json
{
  "annotator": "model-id (single pass; also wrote U)",
  "map": [
    {"id": "m1", "at": ["e1"], "act": "states", "u": ["count"]},
    {"id": "m2", "edge": "r1", "act": "states", "u": ["switch"], "hedged": true},
    {"id": "m3", "edge": "r2", "act": "states", "u": [], "verdict": "organisational", "note": "framing"}
  ]
}
```

- Give either `at` (list of unit/exhibit IDs; disclosure anchors at the last unit in order) OR `edge` (a `D` relation/secondary edge ID), unless `act == "omits"`.
- **`act`:** `states`, `exhibits` (strict set), `implies` (included in charitable, excluded by `--strict`), `asks`, `omits`.
- **Never write `verdict` when `u` is non-empty** (`dens` computes `warranted`, `conditional`, `mistyped`, `unsupported`, `contradicted`, `organisational`). When `u` is empty, `verdict` must be `organisational`, `unsupported`, or `indeterminate`.
- **Every inferential edge in `D`** (`causal-*`, `explanation-*`, `purpose-*`, `mode-means`, `contingency-condition`, `topic-solutionhood`) must have an entry in `M`.
- **`hedged: false`** on a `modelled`, `conditional`, or `hypothesis` relation flags it as `overstated` in `dens audit`.

### Aligned Prose (`*.dens.md` for `dens verify` and `dens plain`)

```markdown
# Author note (ignored by verify/plain)
{} Opening framing clause with no U disclosure.
```{p_fixed p_pub}
code or output exhibit
```
{p_fixed} First premise clause,
{R_same c_same} so the conclusion follows.
```

---

## 3. Coordination with Parallel Research Branches

Check `dens --help` before calling any branch command:

- **`research/explanation-artifact` (PR #9 — `dens.project.v1` / `dens.analysis.v1`):**
  - Unifies `sources`, `domain` (extending `U` with typed `witnesses[]`, `uncertainty`, `audit_trail`), `audiences`, `objectives` (`questions[]` + `authorial[]`: `answer_question`, `explain_known`, `distinguish_rivals`, `preserve_capability`, `delayed_reveal`, `qualify_scope`, `avoid_misleading`), `renderings[]` (with `scenes[]`, stable unit IDs + `supersedes`, `discourse`, `correspondence`, `disclosure.custom_schedules`, `cross_links[]`), and append-only `provenance[]`.
  - Use `dens project migrate <case> --out project.json` to lift a legacy case directory; use `dens project update` for incremental edits; use `dens project compare` / `sequence` for zero-LLM rendering and schedule diffs; use `dens pipeline` for persisted stage-by-stage runs.
- **`research/explanatory-effects` (PR #3):** `dens effects <case> [--focus <claim>] [--at <unit>] [--strict] [--budget N] [--assume ...] [--withhold ...]` checks scoped evidence, reasoning height bounds, and witness gain when accepted facts stay fixed ("how true").
- **`research/witness-premises`:** `dens suggest <case> [--from-draft] [--at <unit>] [--observer facts|why|premise_basis|exact] [--brief]` surfaces question-independent explanatory opportunities without reading `Q`.
- **`research/focus-retrieval`:** `dens focus <case> [--model ...] [--cap N] [--retrieval-budget N] [--height-budget N] [--no-lean]` evaluates bounded working-memory focus, retrieval costs, and callbacks.

---

## 4. Protected Text & Provenance Rules

- Protected sources (e.g., documentary subtitles, copyrighted scripts) and any packets containing their wording stay inside `$DENS_CORPUS`.
- Publish only text-free artifacts (`dens publish <private> <public>` or `dens project redact`) and run `DENS_CORPUS=../dens-corpus dens leakcheck . --allow corpus/leak-allow.json` before pushing.
- Record model/tool names inside artifact provenance (`annotator`, `provenance[]`), never as Git commit authors, co-author trailers, or PR footers.
