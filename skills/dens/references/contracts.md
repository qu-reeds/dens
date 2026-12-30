# dens file contracts

The fields and closed vocabularies of each file, for creating or repairing one. dens is the judge: run `dens check-d` and `dens validate`.

---

## 1. Folder

```text
<piece>/
  U.json  Q.json  audience.json    # inherited by every version folder
  objectives.json                  # operations for `dens project update`
  witness.py  witness.json         # optional executable checks, output {"checks": {...}}
  brief/case.json                  # {"id": "brief", "units": []}: lets `plan`, `verify` and `suggest` run before any text exists
  draft.dens.md
  v1/
    edus.txt                       # one clause a line; fenced blocks are exhibits
    case.json                      # written by `dens units`; add "title" and "situation"
    D.json  M.json                 # never inherited; D.<name>.json and M.<name>.json for further annotators
```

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
- **Evidence `kind`:** `run`, `code`, `proof`, `paper`, `document`, `broadcast`, `observation`, `stress`, `other`.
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

- `kind`: `what`, `why`, `transfer`, `limit`, `other`. `dens project migrate` refuses any other, and `dens validate` does not notice.
- `goal`: list of U claim/relation IDs; wrap alternatives in a nested list (`[["R1", "R2"]]`).
- `wrong`: every ID listed must have status `unsupported` or `contradicted` in `U.json`.

### `M.json` — Correspondence Map (`dens validate <case>`)

```json
{
  "annotator": "model-id (single pass; also wrote U)",
  "graph": {"file": "D.json", "sha256": "…", "edges": {"…": "…"}},   // written by `dens bind`, never by hand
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
- **`graph`** says which D the edge IDs mean. Run `dens bind <case>` once the map is written. If D changes later, `dens bind <case> --rebind` lists the edges
  that changed, and `--accept EDGE …` takes those whose entries you have re-read. A mismatched pair is refused.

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

## 3. The project file

`dens project migrate <piece> --out p.json` turns the folder into one `dens.project.v1` file, and `dens project export` writes case folders
back. While writing, treat the folder as the source and the project file as something you rebuild. The full contract is `docs/ARTIFACT-SPEC.md` in the
dens repository.

**Objectives** (`upsert_objective`): `id`, `kind`, `targets`, and optionally `mode` (`charitable` or `strict`), `min_retro_lag`, `priority`.

| `kind` | `targets` | Holds when |
|---|---|---|
| `preserve_capability`, `answer_question` | `questions` | each is licensed; `compare` reports the first kind when it regresses |
| `explain_known` | `claims` | each has an explanatory relation the reader can reach |
| `distinguish_rivals` | `rivals` | each is excluded by the end |
| `delayed_reveal` | `claims` | each is shown first and explained later, by at least `min_retro_lag` if given |
| `qualify_scope` | `relations` | none is overstated |
| `avoid_misleading` | `forbid`, `questions` | none is conveyed, and no question is misled |

**Editing a project file directly** suits a project that has no folder. `dens project update` takes a list of operations and validates
the result: `edit_unit_text`, `upsert_unit`, `upsert_claim`, `upsert_relation`, `upsert_question`, `set_discourse`, `set_correspondence`,
`rebind_correspondence`, `set_disclosure_schedule` and others. `edit_unit_text` leaves the annotations of that unit alone, so re-read them
yourself. After `set_discourse`, the same update must rebind each map on that graph.

---

## 4. Protected text and provenance

- Protected sources (e.g., documentary subtitles, copyrighted scripts) and any packets containing their wording stay inside `$DENS_CORPUS`.
- Publish only text-free artifacts (`dens publish <private> <public>` or `dens project redact`) and run `DENS_CORPUS=../dens-corpus dens leakcheck . --allow corpus/leak-allow.json` before pushing.
- Record model/tool names inside artifact provenance (`annotator`, `provenance[]`), never as Git commit authors, co-author trailers, or PR footers.
