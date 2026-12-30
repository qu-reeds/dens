---
name: dens
description: >-
  Use when drafting, outlining, revising, summarising, or auditing explanatory
  prose, technical docs, tutorials, threads, or timed transcripts with the
  installed dens instrument. Guides an agent to lift a narrative skeleton
  (A -> B -> C -> D) and source evidence into persistent clause-level eRST and
  grounded inferential artifacts, preserve or strengthen the intended
  inferential trajectory (dependencies, witnesses, callbacks, delayed reveals),
  and compare candidate renderings deterministically without runaway LLM
  review loops.
---

# Using `dens` for Constructive Explanatory Writing

`dens` keeps three things strictly apart:

1. **What the discourse presents (`D`)** — clause-level eRST relations and signals.
2. **What is so (`U`)** — source-grounded claims, typed world relations, rivals, and evidence/witnesses.
3. **What a reader can reach (`K(t)`)** — computed deterministically from `U`, an explicit `audience`, and the text-to-world map (`M`), never hand-scored.

Use `dens` to **discover, arrange, compare, and preserve explanatory connections** along the author's intended inferential trajectory—not merely to lint errors, and never to chase a single density score.

For exact JSON field contracts, closed vocabularies, and research-branch schemas, read [`references/contracts.md`](references/contracts.md) only when creating or repairing files.

---

## 1. Check What Is Installed First

Run `dens --help` once. Do not invent flags or assume unmerged research branches exist.

| Status | Commands / Capabilities | How to use |
|---|---|---|
| **Installed (`master`)** | `units`, `check-d`, `validate`, `packet {discourse,map,review}`, `draft` (needs external `isanlp_rst` Python), `agree`, `agree-m`, `audit`, `timeline`, `why`, `profile`, `stress`, `rs4`, `plan`, `verify`, `plain`, `sequences`, `publish`, `leakcheck` | Default toolkit used in every workflow below. |
| **Parallel research branches** (use only if `dens --help` lists them) | `research/explanation-artifact`: `dens project {migrate,validate,export,rs4,redact,hydrate,update,analyze,compare,sequence,semantics}`, `dens pipeline {init,machine,packet,ingest,agree,assemble,analyze,status}` (`dens.project.v1` / `dens.analysis.v1`)<br>`research/explanatory-effects`: `dens effects` (scoped evidence, height budget, witness gain at fixed facts)<br>`research/witness-premises`: `dens suggest` (question-independent opportunities)<br>`research/focus-retrieval`: `dens focus` (bounded focus, retrieval costs, callbacks) | If `dens project` is installed, prefer it over ad-hoc scripts for multi-rendering diffs, custom disclosure schedules, and incremental updates. Do not reimplement `dens.project.v1` here. |
| **Proposed / not implemented** | Automatic full eRST parsing (secondary edges + all 9 signal classes), automatic distinguishing-example synthesis from arbitrary repos, multi-medium explanation compiler (`account.distinguish`/`arrange`/`compare`), automated LLM judge loops | Never expect `dens` to run these. |

---

## 2. Computation vs Semantic Judgement (Anti-Loop Rules)

Keep the boundary explicit. Never fall into the failure mode where one LLM invents a huge ontology, another LLM critiques the whole thing, the first rewrites it, and simulated readers/graders burn tokens without a stopping rule.

| Always deterministic code (`dens`, zero LLM calls) | Bounded semantic judgement (LLM or human, persisted once) |
|---|---|
| Source alignment & SHA-256 hashing (`dens units`), eRST tree/projectivity/secondary-edge & signal-span checks (`dens check-d`), connective hints (`dens.signals`), schema & reference checks (`dens validate`), link verdicts (`dens audit` — never write verdicts by hand), closure/timeline/charitable-vs-strict/bridges/leverage/rivals (`timeline`, `why`, `profile`), invariance attacks (`stress`), prerequisite planning & tagged-prose checks (`plan`, `verify`, `plain`), agreement stats (`agree`, `agree-m`), redaction & leak checks (`publish`, `leakcheck`). | Refining EDU clause cuts; annotating `D` from the text alone; grounding a tightly scoped `U`, `audience`, and `Q` from real sources; writing `M`; adjudicating specific logged ambiguities (`alt`, `closest_calls`). |

**Hard guardrails:**

1. **Scope `U` tightly.** Model only the claims, typed relations, rivals, and plausible mistakes (`unsupported`/`contradicted`) relevant to the passage's explanatory trajectory and audience. Never generate an exhaustive domain encyclopedia.
2. **Never run whole-graph LLM review-revise loops.** Repair structural, alignment, reference, connective, and premise-order errors with deterministic validators (`check-d`, `validate`, `verify`). Reserve extra model judgement only for specific unresolved semantic distinctions.
3. **Persist and reuse.** Put shared `U.json`, `Q.json`, `audience.json`, and optional `witness.py`/`witness.json` in a parent directory; put each draft/rendering in a child folder (`v1/`, `v2/`, `short/`). That layout is directly supported on `master` and losslessly migratable to `dens.project.v1` via `dens project migrate`. Update only the layer or rendering that genuinely changed.
4. **Bound independent review.**
   - *Ordinary drafting:* single-pass `D`/`M` + deterministic analysis/verify is sufficient. Record provenance honestly (`"annotator": "<model-id> (also wrote U)"`). Because `dens verify` trusts tags, commission **at most one** blind fresh-session `M` pass on stripped prose (`dens plain`) for high-stakes drafts, and reconcile only concrete discrepancies.
   - *Research audit:* at most **one** independent second `D` (`dens agree --list`) and **one** blind `M` review (`dens packet review`, `dens agree-m`), followed by **one** rule-based adjudication pass (`runbook/README.md`). Preserve unresolved calls as `alt` or `indeterminate`; never iterate to force consensus.
5. **Stop at a usable checkpoint.** Stop revising once deterministic checks pass, target trajectory properties hold (see Section 5), and no counterfeit/overstated link remains.
6. **Reader experiments are optional research, not drafting.** `runbook/reader.md`, `runbook/grade.md`, and `experiments/readers/` belong only to prospectively bounded studies (with a frozen contract committed before data). Never run simulated reader/grader loops during ordinary writing.

---

## 3. Core Mindset: Preserve the Intended Inferential Trajectory

When a writer supplies a narrative skeleton `A -> B -> C -> D` (outline, rough draft, thread, or script), **do not flatten it into a list of topics to summarise**. Recover *why* those beats belong in that order:

- **Dependencies:** which claims/premises introduced in `A` or `B` unlock a relation or conclusion in `C` or `D`.
- **Witness uses:** where concrete exhibits (code, output, table, measurement, shot) establish a claim or separate rival explanations.
- **Disclosure order & deliberate tension:** where an observation or puzzle is introduced *before* its mechanism so that rivals stay live (`rivals_live`) until a later beat resolves them.
- **Retrospective enrichment (`retro`):** where a later unit explains an earlier observation (`explains X, first shown N earlier` in `dens timeline`), or enriches a known fact with its reason ("how true").
- **Intended transfer / leave-open beats:** conclusions meant for the reader to derive themselves (`leave` moves in `dens plan`, `"kind": "derived"` in `U`).

**Do NOT optimize for:**
- **Maximum immediate answerability:** answering everything at the start destroys suspense, callbacks, and delayed reveals.
- **Verbosity or repetition:** `dens stress` verifies that repeating disclosures or padding with unrelated true facts adds zero manifest gain.
- **More graph edges or connectives:** adding `"so"`/`"because"` raises surface counts without adding warranted inference (and creates counterfeit links when `U` does not support them). Four in five explanations in GUM carry no explicit connective.

---

## 4. Workflows

### Workflow A — Lift an Outline, Draft, or Transcript into Persistent Artifacts

Use this when starting from an existing draft, `A -> B -> C -> D` skeleton, or `.srt` transcript.

1. **Segment and lock source alignment (deterministic).**
   One clause per line in `edus.txt`; put code, tables, or visual exhibits in fenced blocks (` ``` `). Keep the source file immutable.

   ```bash
   mkdir -p work/my-piece/v1
   dens units --source work/my-piece/source.md \
     --edus work/my-piece/v1/edus.txt \
     --case work/my-piece/v1
   # For timed transcripts/subtitles (private sources stay in $DENS_CORPUS):
   # dens units --srt "$DENS_CORPUS/ep.en.srt" --start 1926 --end 2227 \
   #   --edus lines.txt --case "$DENS_CORPUS/annotations/my-scene"
   ```

2. **Annotate `D` from the text alone (record uncertainty).**
   Generate the packet (`dens packet discourse work/my-piece/v1 > work/my-piece/v1.D.md`) or follow `runbook/discourse.md`. Keep truth judgements out of `D`. Record hesitant calls in `notes` with `alt`. Validate and repair deterministically before adopting:

   ```bash
   dens check-d work/my-piece/v1 work/my-piece/v1/D.a.json
   cp work/my-piece/v1/D.a.json work/my-piece/v1/D.json
   ```

   *Note:* Only use `dens draft --python <env>` if an external `isanlp_rst` interpreter is installed, and treat its output strictly as an unverified draft (it misses ~63% of causal and ~68% of explanation relations).

3. **Ground `U`, `audience`, and `Q` in the shared parent directory.**
   Write `work/my-piece/U.json`, `audience.json`, and `Q.json` from real sources (code, runs, papers — never the draft itself). Put executable checks in `witness.py` -> `witness.json` when available.
   - Split compound claims; mark reader-derived targets `"kind": "derived"`.
   - Use only `U` relation types (never eRST labels); list all joint premises; encode forward direction (`evidences` for effect -> cause).
   - Record real uncertainty honestly (`modelled`, `conditional` with `conditions`, `hypothesis`) and include plausible wrong links (`unsupported`/`contradicted`) plus `rivals` with `excluded_by`.
   - Freeze `Q.json` around the author's intended capabilities (`what`, `why`, `transfer`, `limit`) and lures (`wrong`) **before** mapping.

   ```bash
   dens validate work/my-piece/v1
   ```

4. **Map `M` and run one bounded gap pass.**
   Build `M.json` (`dens packet map work/my-piece/v1 > work/my-piece/v1.M.md` or follow `runbook/map.md`). Never write `verdict` when `u` is non-empty; `dens` computes it. Distinguish `states`/`exhibits` from `implies`, mark `hedged: false` when a `modelled`/`conditional`/`hypothesis` link is stated without qualification, and mark unbacked edges `organisational`/`unsupported`/`indeterminate`. If inferential edges map to nothing, run **one** gap pass to check real evidence and record additions under `U.json`'s `gap_pass` (`[]` if none). Validate:

   ```bash
   dens validate work/my-piece/v1
   ```

5. **Inspect the inferential trajectory deterministically (zero LLM calls).**

   ```bash
   dens audit work/my-piece/v1                  # warranted vs conditional/overstated/counterfeit links
   dens timeline work/my-piece/v1               # charitable: when each claim/relation/rival/retro reveal lands
   dens timeline work/my-piece/v1 --strict      # strict: drops `implies` to expose hidden leaps
   dens why work/my-piece/v1                    # proofs of licensed Qs + minimal `bridges` for open Qs
   dens profile work/my-piece/v1 --json         # leverage (load_bearing vs inert), retro, peak, rivals_live
   ```

   Use these outputs constructively:
   - `why` (`bridges`) shows the smallest undisclosed premises/relations needed to unlock an open question.
   - `timeline` vs `timeline --strict` shows where the trajectory relies on unstated leaps (`implies`) vs explicit grounding.
   - `timeline` (`explains X, first shown N earlier`) and `rivals still live` verify whether callbacks, suspense, and delayed reveals land where intended.
   - `profile --json` (`leverage.load_bearing` vs `leverage.inert`) tells you what carries explanatory weight and what can safely be cut.

---

### Workflow B — Arrange and Draft from a Grounded Account (`plan -> verify -> plain`)

Use this before writing fresh prose, or when exploring alternative arrangements of `A -> B -> C -> D`.

1. **Compare disclosure arrangements deterministically:**

   ```bash
   # Direct (prerequisites first):
   dens plan cases/wend-catch --policy direct --questions q_same q_never
   # Delayed reveal (show observation first, raise question, supply reason later):
   dens plan cases/wend-catch --policy reveal --explain c_same
   ```

   Read `plan` output as obligations, not prose: `observe`/`ask` frame the puzzle; `state` supplies premises; `connect` names valid eRST relations, example connectives, and required `conditions`; `leave` marks transfer/limit questions to leave for the reader.

2. **Write tagged aligned prose (`*.dens.md`) and verify deterministically:**
   Prefix every EDU line with `{id1 id2}` (or `{}` for framing/rhetorical beats) and fenced exhibits with ```` ```{id} ````:

   ```bash
   dens verify cases/wend-catch experiments/construct/wend-catch.v2.dens.md --planned
   dens plain experiments/construct/wend-catch.v2.dens.md > work/clean.txt
   ```

   Fix every reported error (missing planned element, premature dependency, connective without matching relation, unhedged conditional warning, or spoiled `leave` question) before moving on. Remember: `verify` trusts tags—for high-stakes drafts, run one blind `M` pass on `work/clean.txt` as a new version folder.

---

### Workflow C — Trajectory-Preserving Summarisation and Revision Comparison

Treat LLM summarisation, tightening, or re-sequencing as a **transformation** over a fixed grounded project (`U`, `Q`, `audience`, witnesses) under explicit length and audience constraints:

1. **State the trajectory contract before rewriting (3–5 lines in notes or `Q`/objectives):**
   - Which load-bearing relations and witness uses must survive;
   - Which beats must stay in delayed-reveal order (observation before explanation, callback reach, rivals kept live during setup);
   - Which questions stay intentionally left for the reader;
   - Word/length and audience constraints.
2. **Cut from `inert` and redundant spans first, not from load-bearing premises or exhibits.**
3. **Create a sibling rendering (`work/my-piece/v2/`) under the same parent** (reusing `../U.json`, `../Q.json`, `../audience.json` unchanged). Segment and annotate only the new rendering's `edus.txt`, `D.json`, `M.json` (or update only changed units/scenes via `dens project update` if PR #9 is installed).
4. **Compare renderings deterministically:**

   ```bash
   # On master (reuses shared U/Q/audience across sibling versions):
   dens profile cases/mibz2-post9/v053 cases/mibz2-post9/v062
   dens audit cases/mibz2-post9/v053
   dens audit cases/mibz2-post9/v062
   dens timeline cases/mibz2-post9/v062 --strict
   ```

   When `research/explanation-artifact` (PR #9) is installed:
   ```bash
   # Zero-LLM diff between two renderings or two disclosure schedules of the same units:
   dens project compare project.json v053 v062
   dens project compare project.json broadcast broadcast --schedule-a order --schedule-b rule_deferred
   dens project sequence project.json
   ```

5. **Inspect the delta:** confirm the shorter or rearranged version preserves intended licensed/strict capabilities, keeps `counterfeit == 0` and `misled == 0`, preserves intended `retro`/callback structure (not flattened to immediate spoilers), and did not quietly drop a load-bearing witness or premise.

---

## 5. Practical Stopping Checklist

Stop iterating and deliver the draft once all of these hold:

- [ ] `dens validate <case>` (or `dens verify <case> <draft> --planned`) exits `0`.
- [ ] `dens audit` shows `0` counterfeit links (`mistyped`, `unsupported`, `contradicted`) and `0` unhedged `overstated` links on conditional/modelled claims.
- [ ] Intended questions are `licensed` (check `--strict` for claims that must not rely on unspoken leaps) and `misled == 0`.
- [ ] Intended trajectory features survive: load-bearing relations and witness exhibits remain connected; deliberate ambiguity, suspense, callbacks, delayed explanations (`retro`), and `leave` questions were not flattened away.
- [ ] Provenance (`annotator`, single-pass vs blind review, model id) and unresolved uncertainty (`alt`, `indeterminate`, `conditions`) are recorded in the persisted files.
- [ ] If the source is protected (documentary subtitles, private transcripts), raw text and packets stayed inside `$DENS_CORPUS`, only text-free output was published (`dens publish`), and `DENS_CORPUS=... dens leakcheck . --allow corpus/leak-allow.json` passed cleanly.
