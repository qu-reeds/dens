# Can explanatory witnesses become premises?

30 December 2026 · independent research branch from PR #3 (`28cb456`) · [previous record](2026-12-30-checked-effects.md)

## 1. Research question and departure from PR #3

PR #3 (`research/explanatory-effects` at `28cb456`) proved `howTrue`: using an explanatory rule
`r` whose conclusion is already in `s.facts` strictly enlarges the witness record `s.used`
while keeping `s.facts` identical. An independent review asked the sharper follow-up question:

> In the existing PR #3 kernel, do recorded explanatory witnesses in `s.used` actually enable any
> further typed derivation, or are they operationally inert? And if witnesses *can* become typed
> premises, what semantics, observation-relative equivalences, capability theorems, and
> question-independent writing suggestions follow?

This branch leaves PR #3's kernel, generated slices, receipt, and tests intact as a baseline
comparator and develops a witness-dependent extension alongside it.

## 2. Proof of the inert-witness theorem for the PR #3 kernel

In [InertWitness.lean](../formal/Dens/InertWitness.lean), we **prove** the proposed
inert-witness theorem for PR #3's `Dens.Kernel` and `Dens.Bound`:

1. **Quotient homomorphism (`step_erase`, `run_erase`).** Define `erase s := {s with used := []}`.
   Because `ready` never inspects `s.used`, `(run u (erase s) xs).map erase = (run u s xs).map erase`
   for every theory `u`, state `s`, and passage `xs`.
2. **Core bisimulation (`coreEquiv_step`, `coreEquiv_run`).** Any two states with identical
   fact and offer membership (`CoreEquiv s₁ s₂`) succeed on the exact same passages and stay
   `CoreEquiv` after every step, regardless of `used`.
3. **Fixed-fact continuation inertness (`inertHowTrue`).** Under the exact hypotheses of PR #3's
   `howTrue` (`step u s (.use r) = some t` with `r.conclusion ∈ s.facts`), for *every* continuation
   `xs : List Act`:
   - `xs` succeeds from `t` iff it succeeds from `s`;
   - final `facts` and `offers` are identical (`t'.facts = s'.facts ∧ t'.offers = s'.offers`);
   - `∀ w, w ∈ t'.used ↔ w = r ∨ w ∈ s'.used` — recording `r` never unlocks a single other
     witness `w ≠ r` anywhere in the future.
4. **Bounded-layer inertness (`within_entailsOnly`, `inertNonEntailsBound`).** In `Dens.Bound`,
   deleting every non-entailment rule from `u.rules` leaves `Within u g o n p` and
   `(layer u g o n).facts` completely unchanged at every height `n`.

**Exact boundaries (no overclaim).** Inertness applies specifically to `s.used` and fixed-fact
uses. Two things are *not* inert in PR #3 and are proved separately as controls:
- `offers` are not inert (`offersNotInert`, mirroring `Film.factsInsufficient`);
- `.entails` uses whose conclusion is fresh (`r.conclusion ∉ s.facts`) are not inert
  (`newEntailsNotInert`), because they extend `s.facts`.

PR #3's `howTrue` therefore proved **observer-level record growth** over a write-only witness log,
not **derivational capability growth**.

## 3. Witness-dependent typed derivation semantics

[WitnessKernel.lean](../formal/Dens/WitnessKernel.lean) defines `Dens.Witness`, extending rules
with `witnessPremises : List WReq`. Four decidable, monotone witness requirements are supported:

| `WReq` constructor | Matches a witness `w ∈ s.used` when | Monotone in `s.used`? |
|---|---|---|
| `hasRule id` | `w.cert.id == id` | Yes |
| `explains p` | `w.kind.explains && w.conclusion == p` | Yes |
| `explainsFrom p q` | `w.kind.explains && w.conclusion == p && q ∈ w.premises` | Yes |
| `explainsAvoid p a` | `w.kind.explains && w.conclusion == p && a ∉ w.premises` | Yes |

Notice why `explainsAvoid p a` remains monotone: `a ∉ w.premises` is a property of an *individual*
witness `w`, not a universal negation across `s.used`. Adding more witnesses later never
invalidates an existing `a`-free explanation of `p`.

Key checked results:
- **Operational-typing adequacy and invariants:** `wChecked`, `wGrows`, `wPreserves`, `wInvariant`.
- **Conservative embedding of PR #3:** `embed_step` and `embed_run` show PR #3's kernel is
  exactly the `witnessPremises = []` fragment.
- **Semantic soundness (`WModel`, `wSoundStep`, `wSound`):** a model interprets both propositions
  (`holds : String → Prop`) and admitted witnesses (`wHolds : WRule → Prop`), discharging
  `entailsSound` and `witnessSound` without turning causal, historical, or motivational links into
  deductive implications.
- **Surviving passage algebra (`wReplay`, `wLeftRegular`, `wIdempotent`):** because every `WReq`
  is monotone in `s.used`, deterministic witness-dependent passages still form a left regular band
  with identity (`xyx = xy`, `xx = x`).
- **Mutually inductive height bounds ([WitnessBound.lean](../formal/Dens/WitnessBound.lean)):**
  unlike PR #3's `Bound.lean`, height `n+1` facts can now depend on height `n` witnesses (including
  non-entailment witnesses for already-accepted facts). We formalize three strictly positive
  mutually inductive judgments (`WWithinFact`, `WWithinWit`, `WWithinReq`) and prove the exact
  characterizations `wBoundedFact`, `wBoundedWit`, `wMoreBudget`, `wLayerValid`, and `wBoundedSound`.
- **Differential executable checker ([WMain.lean](../formal/WMain.lean) / `wreplay`):** mirrors
  PR #3's `replay`, checking every step, accepted subtrace, and `wLayer` height table against Python
  in [witness.py](../src/dens/witness.py).

## 4. Observation-relative equivalence, capability enrichment, and counterexamples

[ObsEquiv.lean](../formal/Dens/ObsEquiv.lean) separates **static equivalence** (`obs s₁ = obs s₂`)
from **contextual / behavioral equivalence** (`ObsBehavEq u obs s₁ s₂`: identical `Option.map obs`
under every continuation `xs`) and **passage equivalence** (`PassObsEq u obs xs ys`, a two-sided
composition congruence).

1. **Factoring congruence (`factoring_behavEq`, `coarse_behavEq`).** If `s₁, s₂` agree on
   `obsCore` (`facts` and `offers`) and on every `WReq` occurring in `u.rules`, then
   `ObsBehavEq u obsFacts s₁ s₂` holds. In particular, in any theory using only `.explains`,
   two states with identical `(facts, offers)` and identical `obsWhy` (the coarse set of explained
   claims) are behaviorally indistinguishable on `obsFacts`, even with different witness records.
2. **Capability enrichment at fixed accepted facts (`CapExample.capEnrichedAtFixedFacts`).**
   Constructs a single non-entailment explanatory step `wStep u s₁ (.use rWhy) = some s₂` with
   `s₂.facts = s₁.facts` and `s₂.offers = s₁.offers` (`StaticEq obsCore s₁ s₂`), yet
   `FactCapEnriched u s₁ s₂` holds: a typed continuation using `explainsAvoid` derives a new fact
   `p_transfer ∉ s₁.facts` from `s₂` while failing from `s₁`. Hence `¬ ObsBehavEq u obsFacts s₁ s₂`.
   This constructively refutes the inert-witness property in `Dens.Witness`.
3. **Coarse-observer separation (`SeparationExample.coarseObserverSeparation`).** Two states with
   identical `facts`, `offers`, and `obsWhy` (`R_why` from `c_fit` vs `R_why2` from `c_load`, both
   explaining `c_pack`) are separated on `obsFacts` by a continuation requiring
   `explainsFrom "c_pack" "c_fit"`.
4. **Non-monotone limitation (`NonMonotoneCounterexample.nonMonotoneBreaksLeftRegular`).**
   Allowing a negative witness premise ("no witness for `a` is in `used`") breaks left-regularity:
   `[useNeg, useExp]` succeeds while `[useNeg, useExp, useNeg]` fails. Defeasible/default
   negation over `used` therefore lies outside this left-regular fragment.

## 5. Concrete domain probes and discharged soundness

[ProbeModels.lean](../formal/Dens/ProbeModels.lean) discharges `WModel` against the actual domain
models for both probes:

### Banana-row functional-dependency counterexample (`BananaProbe`)
- On the 6 kept rows `[0, 1, 2, 12, 13, 14]` of `Dens.Film.hop`:
  - `row13_row14_fd_counterexample` and `row1_row2_fd_counterexample` prove `word ↛ dest`
    (`"a banana,"` maps to ranks `1 ≠ 2`, i.e. rows `1` vs `2`; `" "` maps to ranks `3 ≠ 4`, i.e.
    rows `12` vs `13`).
  - `wordDoesNotDetermineNext` proves `¬ ∃ f : String → Nat, ∀ i < 6, f (hop .packed i).1 = (hop .packed i).2`:
    the next-row pointer cannot be folded into the shared word dictionary.
  - `nextRowInjective` proves destination ranks form a bijection on kept rows, contrasting with
    word sharing (6 rows, 4 words).
  - `layoutInvariantAllRows` proves `hop .packed i = hop .split i` for all 6 rows.
- `BananaProbe.model` discharges `WModel BananaProbe.u` with zero extra axioms.
- `bananaCapEnriched` proves fixed-fact capability enrichment for BOTH:
  1. `R_hop` (for already-accepted `c_hop`) unlocking `c_layout` via `explainsAvoid "c_hop" "c_pack"`;
  2. `W_fd_banana` (for already-accepted `c_entry`) unlocking `c_need_next` via `hasRule "W_fd_banana"`.

### Wend publication-year transfer probe (`WendPubYearProbe`)
- `separates_iff_injective` proves that a path scheme `(pickup, key source)` prevents all
  cross-file collisions iff `key : Month → α` is injective on `(file_year, file_month)`.
- `pubYearCollides` proves `from-{file_year}.csv` (`key := Prod.fst`) STILL collides on
  `2024-01` vs `2024-02` (both have `file_year = 2024` and share January pickups), showing why a
  vague rule like "include a source-file field" fails.
- `pubMonthOnlyCollides` proves the dual `from-{file_month}.csv` (`key := Prod.snd`) STILL
  collides across years on `2024-01` vs `2025-01`.
- `WendPubYearProbe.model` discharges `WModel WendPubYearProbe.u`.
- `wendPubYearCapEnriched` proves fixed-fact capability enrichment: recording `W_key_inj` for the
  already-accepted `c_never` keeps `facts` identical while unlocking `c_pub_year_collides`.

## 6. Question-independent suggestion prototype

[suggest.py](../src/dens/suggest.py) (exposed opt-in via `dens suggest`) discovers explanatory
opportunities **without ever reading `case.Q` or any reserved questions** (`test_suggest_strictly_blind_to_questions`
verifies identical output with `case.Q = None`). It combines five structural detectors:

1. **Contradicted-link repair** (`repair_contradicted`): finds admissible replacements for blocked
   links (e.g. `R_hop` replacing `X_enable` in `mibz2-post9/v053`, noting `c_pack` avoidance).
2. **Fixed-fact capability enrichment & unexplained accepted facts** (`fixed_fact_capability`,
   `fixed_fact_explanation`): runs `capability_diff` against witness-dependent continuation rules
   and reports observer redundancy under `observer="why"` vs `"premise_basis"`.
   - *Design note from testing:* in PR #3's `mibz2-post9/U.json`, `R_layout` was manually written
     with the same fact premises `["c_word", "c_entry"]` as `R_hop` (anticipating `q_layout`).
     Scoping `capability_diff` to witness-dependent continuation rules avoids silently offering
     unrelated fact-only rules and isolates the genuine witness unlock (`R_hop` → `R_layout_from_wit`
     → `c_layout`).
3. **Unresolved rival exclusion & caveats** (`exclude_rival`, `unexcluded_rival_caveat`): surfaces
   minimal excluding facts (e.g. `c_when` for `v_order`, `c_layout` for `v_enable`) and flags
   unexcluded alternatives (`v_load`, `v_current`, etc.) as scope caveats.
4. **Generic FD counterexample & invariance miner** (`discover_fd_counterexamples`): over any
   finite witness table (here `cases/mibz2-post9/witness.json`), detects exact invariances
   (`layout` leaves `word, dest, steps` invariant per `row`, changing only `bytes_per_entry`) and
   minimal counterexample pairs (`word ↛ dest` on rows `13/14` and `1/2`).
5. **Generic minimal separating-key boundary miner** (`discover_key_counterexamples`): over any
   parameterized output schema (`Differ(file_year, file_month)` with unconstrained pickup
   `(year, month)`), discovers the unique minimal separating key `["file_year", "file_month"]` and
   concrete colliding pairs for every strict subset (`["file_year"]`, `["file_month"]`) and
   prefix-only subset (`["year"]`, `["month"]`, `["year", "month"]`).

## 7. Blinded equal-length comparison (PR #3 vs ordinary LLM vs suggestion-guided)

Full reproducible results and Lean-checked traces live in
[experiments/witness-premises/RESULTS.md](../experiments/witness-premises/RESULTS.md), regenerated
by [compare.py](../experiments/witness-premises/compare.py).

**Blinding protocol.** Four isolated subagent instances generated the blinded drafts from sanitized
prompts containing only the audience prior and source facts (plus the raw question-blind
`suggest.py` brief in the suggested arm), with tool use forbidden and zero exposure to `Q.json` or
any reserved probe questions. Every `.dens.md` file's plain text is asserted byte-for-byte equal to
its `.raw.txt` output.

**Summary of checked structural coverage (equal length within each blinded pair):**

- **Wend (180 words exact across all 3 arms):**
  - PR #3 `wend.dens.md` (180 words, 14 lines, **saw `Q`**): **4/7** (`q_same`, `q_loss`, `q_never`,
    `q_pickup`); excludes `v_data` only; misses `v_order`, `q_declared`, `q_pub_year`, `q_pub_month`.
  - Blinded Ordinary LLM (180 words, 8 lines, blind): **4/7** (`q_same`, `q_loss`, `q_never`,
    `q_declared`); excludes `v_data`, `v_order`; misses all three naming-transfer probes
    (`q_pickup`, `q_pub_year`, `q_pub_month`).
  - Blinded Suggestion-Guided (180 words, 7 lines, blind + `suggest`): **7/7** including all three
    naming-transfer probes (`q_pickup`, `q_pub_year`, `q_pub_month`), excludes `v_data` and `v_order`.
- **Banana / `mibz2-post9` (120 words exact across blinded arms; PR #3 tweets are 39–44 words):**
  - Blinded Ordinary LLM (120 words, 4 lines, blind): **6/8 direct** (7/8 under an external
    `R_layout_from_wit` probe, because it supplied `R_hop` without stating `c_layout` explicitly);
    **fails `q_fd_next`** both directly and under probe despite printing all 6 banana rows.
  - Blinded Suggestion-Guided (120 words, 5 lines, blind + `suggest`): **8/8 direct** (and 8/8
    +probe), deriving both `c_layout` and `c_need_next` via checked witness-dependent rules and
    excluding `v_enable`.

## 8. Precise limitations and non-claims

1. **No human validation.** Nothing in this branch measures human comprehension, readability,
   retention, or reader preference. All scores are checked formal consequences of explicit,
   auditable line-by-line annotations under stated models.
2. **Density vs pacing trade-off.** At 180 words on Wend, the suggestion-guided draft achieved
   7/7 coverage by compressing into 7 sentences (25.7 words/line) versus PR #3's conversational
   14-line reveal cadence (12.9 words/line). Whether higher boundary-case density helps or overloads
   human readers is an open empirical question.
3. **Annotation and scope boundaries.** Both 120-word banana drafts omitted the post-hoc
   commit-date qualification on `R_why`/`R_why2` (so `q_pack` depends on enabling those scope keys)
   and omitted `c_short` (real Wikidata 1-byte hops, absent from the short source brief).
4. **FD miner noise.** Unfiltered single-attribute FD mining also surfaces true-but-low-salience
   failing FDs (e.g. `steps ↛ word`, `steps ↛ dest` in the banana table). Ranking failing FDs by
   explanatory salience without overfitting to known questions remains open.
5. **External trust boundary for witness-dependent rules and finite test domains.** `WModel`
   soundness is discharged per domain model, not automatically from arbitrary JSON. Likewise,
   `discover_key_counterexamples` checks collisions on a finite parameter domain; proving universal
   collision-freedom requires the Lean proof (`separates_iff_injective`), not finite enumeration.
6. **Monotone fragment only.** Non-monotone witness negation (`w ∉ used`), belief withdrawal,
   and defeasible correction break left-regularity (`nonMonotoneBreaksLeftRegular`) and remain
   outside this calculus.

## 9. Reproduction

```sh
python -m pip install -e '.[test]'
(cd formal && lake build && lake env lean Audit.lean)
python -m pytest -q tests/test_witness.py tests/test_effects.py tests/test_graphs.py
python experiments/effects/slices.py | diff -u formal/Dens/Slices.lean -
python experiments/effects/receipt.py | diff -u experiments/effects/RESULTS.md -
python experiments/witness-premises/compare.py | diff -u experiments/witness-premises/RESULTS.md -
dens suggest cases/wend-catch --brief
```

All PR #3 checks remain green and byte-for-byte identical alongside the new witness-premises
proofs, tests, and receipt.
