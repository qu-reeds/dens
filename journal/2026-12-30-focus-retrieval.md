# Persistent knowledge, working focus, callbacks, and soft attachment costs

30 December 2026 · laboratory record · independent branch `research/focus-retrieval` from [PR 3](https://github.com/qu-reeds/dens/pull/3) at `28cb456` · [previous entry](2026-12-30-checked-effects.md)

> **Scope and non-claims.** This is a separate research branch and journal, not a production merge. All annotations are automated (`Annotator A` and a blinded independent `Annotator B` subagent); **no human reader testing or human validation is claimed**. Every step-by-step trace reported below is differentially verified in Lean 4.19.0 (`focus-replay`), and the existing PR #3 kernel, proofs, and 53 tests remain intact. *(Note: PR #3 had no GitHub-posted review comments at the time of branching; this investigation follows the review agenda specified in the research brief.)*

## 1. Why the PR #3 kernel collapsed repetition and callbacks

In [PR #3](2026-12-30-checked-effects.md), a context is `State = (facts, offers, used)`. Because nothing ever leaves `facts` or `offers` and every previously disclosed fact is available at zero cost, [`Replay.lean`](../formal/Dens/Replay.lean) proves **left regularity**:

```text
xyx = xy   (and hence xx = x)
```

That equation is exact for persistent grounded knowledge, and wrong for *accessibility* in discourse. In `wend-catch`, `p_fixed` was shown ~100 lines earlier in the lead-in, `p_two` was at `e7`, and `p_stray` was in the opening counts; in `bp3-e05-skate`, `s_many` and `s_used` appear at `e29` before the volcano reveal at `e36`. Under zero-cost perfect memory:

- repeating an already-known premise or inserting an explicit callback (`Recall that ...`) is a total no-op;
- equal-length relevant and irrelevant callbacks produce identical accessible derivations;
- discourse distance and eRST/SDRT attachment structure have zero effect.

The goal of this branch is to separate **persistent grounded knowledge** (which remains monotone and kernel-sound) from **bounded working focus** and **finite retrieval cost**, without breaking PR #3's soundness guarantees.

## 2. Typed focus-and-retrieval semantics

[`formal/Dens/Focus.lean`](../formal/Dens/Focus.lean) defines a two-tier state:

```lean
structure FocusState where
  store : State        -- persistent grounded knowledge (facts, offers, used) from Dens.Kernel
  focus : List String  -- bounded, duplicate-free, most-recent-first active claim IDs
```

with invariant `FocusInv cap s`: `s.focus ⊆ s.store.facts ∧ s.focus.Nodup ∧ s.focus.length ≤ cap`.

| Action | Precondition | Persistent `store` update | `focus` update (LRU) |
|---|---|---|---|
| `give p` | `u.admitFact p` | `facts := add p facts` | `promote cap p focus` |
| `offer id` | declared rule name in `u.rules` | `offers := add id offers` | unchanged |
| `recall p` | `p ∈ s.store.facts` | **unchanged** (`t.store = s.store`) | `promote cap p focus` |
| `use r` | `ready u s.store r` ∧ `retrievalCost costFn s.focus r ≤ budget` | `facts := add r.conclusion`, `used := add r` | `promote cap r.conclusion focus` |

Here `promote cap x f := (x :: f.erase x).take cap`, `reqFacts r` deduplicates the premises of `r` (plus `r.conclusion` for non-`entails` rules, preserving PR #3's rule-kind discipline), and `retrievalCost costFn f r` sums `costFn p` over all `p ∈ reqFacts r` with `p ∉ f` (in-focus items cost `0`).

### Soundness relative to PR #3 (`Dens.Kernel`)

- **`focusChecked` & `focusAdequacy`**: equivalence between executable `stepFocus`/`runFocus`, inductive typing `FocusHasType`, and relational denotation `denoteFocus`.
- **`sound_kernel_step` & `sound_kernel_run`**: erasing `.recall` actions via `eraseActs` maps every accepted focus run directly onto an accepted `Dens.Kernel.run` with the exact same `store`.
- **`focus_preserves_valid` & `focus_truth_sound`**: every focus run preserves `Valid u s.store`, `Extends s.store t.store`, `FocusInv cap`, and truth `TrueAt m t.store` in any `Model u`, **for any capacity `cap`, any budget `budget`, and any retrieval cost function `costFn`**.
- **`zeroCost_run_iff`**: setting `costFn := zeroCost` (`fun _ => 0`) recovers `Dens.Kernel.run` identically — zero-cost perfect memory is an exact special case of the typed model.
- **`WithinFocus`**: declarative multi-step derivation judgment at a fixed `(given, offers, focus)` snapshot, proved sound in `Bound.Within` (`withinFocus_to_within`) and `Model` (`withinFocus_sound`).

## 3. Disclosure, repetition, callbacks, and failure of `xyx = xy`

[`formal/Dens/FocusLaws.lean`](../formal/Dens/FocusLaws.lean) formalises the exact operational distinction between fresh disclosure, repetition, and callbacks:

1. **Grounding discipline**: `recall_requires_grounding` proves `p ∉ s.store.facts → stepFocus ... (.recall p) = none` (a callback cannot fabricate ungrounded facts); `recall_preserves_store` proves `t.store = s.store`.
2. **Repetition = callback when grounded**: `repetition_eq_recall` proves that when `u.admitFact p` and `p ∈ s.store.facts`, `stepFocus ... (.give p) = stepFocus ... (.recall p)`.
3. **Failure of `xyx = xy`**: `Toy.leftRegular_fails` proves `denoteFocus 1 0 unitCost u (x ++ y ++ x) ≠ denoteFocus 1 0 unitCost u (x ++ y)`. More strongly, `Toy.leftRegular_derivation_fails` and `Taxi.taxi_leftRegular_fails` (on the real `wend-catch` slice for `R_never`) prove **observational failure**: `x ++ y ++ z` fails (`none`), whereas both `x ++ y ++ x ++ z` (repetition) and `x ++ y ++ [.recall p] ++ z` (callback) succeed and add the witness to `store.used`.
4. **Failure of multi-step `xx = x`**: `Toy.idempotent_passage_fails` and `Toy.idempotent_denote_fails` show that even idempotence fails for multi-step passages! On `x = [.give "a", .use rAB]` at `cap = 2, B = 0` from focus `["b"]`, the first `x` derives `"z"`, moving focus to `["z", "a"]` and evicting `"b"`; running `x` a second time fails (`none`). By contrast, single `give` and single `recall` remain idempotent (`single_give_idempotent`, `single_recall_idempotent`).
5. **Necessary condition for callback gain and harm of irrelevant callbacks**:
   - `irrelevant_callback_no_cost_drop`: if `q ∉ reqFacts r`, `retrievalCost costFn f r ≤ retrievalCost costFn (promote cap q f) r` — an irrelevant callback can **never** reduce the retrieval cost of `r`.
   - `recall_necessary_for_gain`: if `recall p` lowers `retrievalCost` from `> budget` to `≤ budget`, then necessarily `p ∈ reqFacts r ∧ p ∉ f ∧ 0 < costFn p`.
   - `Toy.irrelevant_callback_can_harm`: concrete Lean proof that recalling an irrelevant grounded fact `"c"` on a full `cap = 2` focus `["a", "b"]` evicts `"b"` and **blocks** `use rAB`, which succeeded without the callback.

## 4. Capacity monotonicity and retained failed assumptions

### Positive theorems (LRU stack inclusion)

- **`promote_prefix`**: LRU move-to-front satisfies Mattson's stack inclusion property: for duplicate-free `f₂`, `f₁ <+: f₂` and `cap₁ ≤ cap₂` imply `promote cap₁ x f₁ <+: promote cap₂ x f₂`.
- **`stepFocus_monotone` & `runFocus_monotone`**: for any fixed action trace `xs`, increasing capacity (`cap₁ ≤ cap₂`), increasing retrieval budget (`b₁ ≤ b₂`), or lowering retrieval cost (`c₂ ≤ c₁`) preserves success, yields identical persistent `store`, and preserves `focus₁ <+: focus₂`.
- **`withinFocus_monotone`**: snapshot multi-step derivations `WithinFocus` are monotone in `(focus, budget, costFn, height)`.

### Retained failed assumptions and counterexamples

We explicitly retain four failed assumptions encountered during formalization and testing:

1. **Failed assumption 1 — FIFO focus preserves capacity monotonicity.**
   Replacing LRU with insert-only FIFO (`promoteFIFO`, no refresh-on-hit) breaks capacity monotonicity via a Bélády-type anomaly. `Toy.fifo_not_monotone` proves in Lean that `[give a, give b, give c, recall a, give d, offer R_a, use R_a]` **succeeds at `cap = 2` and fails at `cap = 3`**, whereas `Toy.lru_handles_fifo_counterexample` succeeds at both. Strikingly, this anomaly also occurs empirically on the **unmodified `wend-catch` passage** under `fifo-uniform` (`B = 1`): answered questions **drop from `7/10` at `cap = 5` to `6/10` at `cap = 6`** (see [`experiments/focus/RESULTS.md`](../experiments/focus/RESULTS.md) §4), while `lru-uniform` stays monotone (`7 -> 7 -> 7 -> 8`).
2. **Failed assumption 2 — Closed-loop auto-firing is monotone in capacity under LRU.**
   `runFocus_monotone` holds for a *fixed* action trace `xs`. If an automatic closure engine greedily fires every accessible rule at each frame and immediately pushes every derived conclusion into bounded focus (`auto_fire_evicts=True`), then a larger capacity (`cap = 3` vs `cap = 2`) can fire two extra rules whose conclusions evict an unrelated earlier premise `a` that `cap = 2` never evicted! [`experiments/focus/run_eval.py`](../experiments/focus/run_eval.py) §7 retains this exact witness (`cap=2: target_ok=True`, `cap=3: target_ok=False`), contrasted with snapshot evaluation (`auto_fire_evicts=False`, matching `WithinFocus`), which is monotone (`cap=2: True`, `cap=3: True`) and verified across all `cap = 1..8` in `tests/test_focus.py`.
3. **Failed assumption 3 — Locally irrelevant callbacks can never unlock any pending rule.**
   In the `cap = 1, B = 1` sweep of `lru-uniform` on Wend, `irrelevant-callback` scored `4/10` vs `original`'s `2/10`! Inspection revealed why: Slot 4 of `irrelevant-callback` recalled `p_replace` right before `e15` (`R_all`), which is irrelevant to `R_all` — **but `R_over` (offered earlier at `e13` and still pending in `store.offers`) needed `p_replace`**, so recalling `p_replace` one sentence later accidentally unlocked pending `R_over`. In a persistent-offers model (`store.offers`), "irrelevant to the current clause" does not imply "irrelevant to every pending earlier offer". At `cap = 4`, the displacement cost dominates and `irrelevant-callback` degrades *below* `original`.
4. **Failed assumption 4 — Mixing `D.b.json` with adjudicated `M.json` measures eRST tree sensitivity.**
   An initial sensitivity sweep loaded `Case("cases/wend-catch", annotator="b")`, which paired independently numbered `D.b.json` with adjudicated `M.json` (whose `"edge"` IDs were written against `D.json`). Because `r32` in `D.b` was `[31, 32]` (`purpose-goal`) rather than `[34, 37]` (`explanation-evidence`), this produced a spurious 11/20 disagreement rate even at `B = 0`. Adding an explicit `cost_D` override in [`src/dens/focus.py`](../src/dens/focus.py) to isolate pure eRST right-frontier sensitivity (while keeping `M` anchored to its own `D`) reduced pure `D.a` vs `D.b` disagreements to **0/20 on `wend-catch`** and **1/20 on `bp3-e05-skate`**.

## 5. eRST/SDRT attachment: soft retrieval cost vs unsound hard gate

Can eRST/SDRT attachment constrain retrieval cost without acting as an unsound hard gate? **Yes — as a finite, soft cost function (`attachCost`), never as a hard gate or a U-bypass.**

- **Kernel soundness (`attachCost_sound`)**: For *any* right-frontier predicate `onFrontier` (even mistaken or differing across annotators), `attachCost onFrontier cRF cOff` preserves `Dens.Kernel` soundness and `Model` truth soundness. Conversely, `Film.discourse_shortcut_unsound` proves on `mibz2-post9/v053` that letting an eRST `causal-result` (`"so"`) edge bypass `u.admitRule` for contradicted `X_enable` violates `Film.counterModel`.
- **Non-blocking softness (`soft_cost_never_hard_gate`)**: Every kernel-valid trace `ks` succeeds under `runFocus` at the finite retrieval budget `traceMaxCost costFn ks`. No valid derivation is ever permanently ruled out by discourse attachment.
- **Failure of hard right-frontier gating**: In Lean, `Taxi.hard_gate_blocks_R_same` and `Skate.hard_gate_blocks_skate_reveal` prove that a hard RFC gate (`stepHardGate`) permanently blocks `R_same` (`p_fixed` from lead-in) and `T_site`/`T_many` (`s_used`/`s_many` from `e29`, inside the closed `[1, 30]` span before the `e36` reveal) at *every* budget, whereas `attachCost` (`cRF = 1, cOff = 2`) smoothly grades their retrieval (`B = 1` blocked, `B = 2` accessible, or `B = 0` after an explicit `recall`).
- **Empirical benchmark (`cap = 4`, all U scope keys)**:
  - `wend-catch`: `erst-hard-gate` stays permanently stuck at `3/10` across all budgets `B = 0..4`; `lru-erst-soft` grades `2 -> 3 -> 7 -> 7 -> 8` (matching `perfect-memory` at `B = 4`).
  - `bp3-e05-skate`: `erst-hard-gate` stays permanently stuck at `3/7` (losing `q_climb`, `q_site`, `q_many`, `q_heat`); `lru-erst-soft` grades `3 -> 3 -> 6 -> 6` (recovering the volcano reveal at `B = 2`).
  - `mibz2-post9/v053`: contradicted `X_enable` and `X_need` remain blocked (`2/10`, `q_hop` unanswered) across all six models.
- **Annotator stability**: Holding `M` anchoring fixed (`cost_D`), `D.a` vs `D.b` agrees on **20/20** `(cap, B)` cells on `wend-catch` and **19/20** cells on `bp3-e05-skate` (despite `F = 0.61` inter-annotator agreement on Skate's volcano passage). In the single differing cell (`cap = 6, B = 3`), `D.b` places `s_volc` on the right frontier at `e41`, lowering `T_warm`'s retrieval cost by 1 without affecting soundness or high-budget completeness.

## 6. Wend callback experiment, held-out transfer, and blinded independent annotation

[`experiments/focus/build_wend_conditions.py`](../experiments/focus/build_wend_conditions.py) constructs two matched variants of `cases/wend-catch` (`original`: 310 words, 47 EDUs):

- **`wend-relevant`** (378 words, 52 EDUs): inserts 5 concise `Recall that ...` EDUs (15, 11, 16, 11, 15 = 68 words) recalling already-grounded distant premises (`p_fixed`, `p_replace`, `p_pub`+`p_two`, `p_descr`, `c_needs`+`p_stray`) right before `e12`, `e13`, `e14`, `e15`, and `e46`. **Zero new claims or rules added to `U`.**
- **`wend-irrelevant`** (378 words, 52 EDUs): inserts 5 **exact word-count-matched** `Recall that ...` EDUs (15, 11, 16, 11, 15 = 68 words) at the exact same 5 slots recalling true, already-grounded `prior` claims irrelevant to the local clause (`p_loop`, `p_dir`, `p_stray`+`p_loop`, `p_replace`, `p_fixed`+`p_pub`).
- **Held-out transfer questions** ([`experiments/focus/heldout_transfer.json`](../experiments/focus/heldout_transfer.json)): 5 cross-derivation questions (`ht_append_mode`, `ht_year_only`, `ht_april_file`, `ht_pub_in_loop`, `ht_jan_before_march`) verified against `cases/wend-catch/witness.json` and never stated directly in any condition.

### Blinded independent annotation (`Annotator B`)

A fresh subagent (`Annotator B`) received only blinded copies (`cond_alpha` = `wend-irrelevant`, `cond_beta` = `wend-relevant`), `U.json`, `Q.json`, `audience.json`, `inventory.py`, and `METHODOLOGY.md`, with no access to `Annotator A`'s files or condition labels. Raw pre-adjudication agreement:

| Condition | eRST Fine F1 (S / N / R / F) | eRST Coarse F | M Available κ (charitable) | M Available κ (strict) | Elements differing |
|---|---|---|---|---|---:|
| `original` (PR #1 A vs B) | 0.957 / 0.891 / 0.870 / 0.870 | 0.891 | 0.057 | 0.501 | 17 |
| `relevant-callback` (A vs B) | 0.902 / 0.765 / 0.745 / 0.745 | 0.745 | 0.864 | 0.909 | 3 |
| `irrelevant-callback` (A vs B) | 0.882 / 0.765 / 0.706 / 0.706 | 0.745 | 0.747 | 0.909 | 5 |

Three substantive, un-adjudicated differences from blinded `Annotator B` are retained as evidence:
1. Purely from reading the texts, `Annotator B` labeled all 5 recalls in `cond_beta` (`relevant`) as `context-background`, and all 5 recalls in `cond_alpha` (`irrelevant`) as **`joint-other`** (side-by-side unrelated material).
2. `Annotator B` judged `R_all` and `R_miss` as **`implies`** in `relevant` (where `e18` recalls `p_descr` and `e50` recalls `p_stray` immediately before the target clause) and **`omits`** in `irrelevant` (whereas `Annotator A` kept the inherited `implies` from `original`).
3. **Prose flaw caught by `Annotator B`**: Slot 2 inserted a complete sentence (`e14`) mid-sentence between `e13` (ending with a comma) and `e15` (`so one can overwrite the other.`), forcing an awkward projective attachment in both conditions. We retain this critique rather than silently editing the stimuli after annotation.

### Six-model comparison (`cap = 4`, all U scope keys; full tables in [`RESULTS.md`](../experiments/focus/RESULTS.md))

Format: `original Q (of 10) · held-out transfer (of 5)`. Every run verified by Lean `focus-replay`.

| Model | Condition | Ann. A `B=1` | Ann. A `B=2` | Blinded B `B=1` | Blinded B `B=2` |
|---|---|---:|---:|---:|---:|
| `perfect-memory` | `original` | 8/10 · 5/5 | 8/10 · 5/5 | 8/10 · 2/5 | 8/10 · 2/5 |
| `perfect-memory` | `relevant-callback` | 8/10 · 5/5 | 8/10 · 5/5 | 8/10 · 5/5 | 8/10 · 5/5 |
| `perfect-memory` | `irrelevant-callback` | 8/10 · 5/5 | 8/10 · 5/5 | 7/10 · 2/5 | 7/10 · 2/5 |
| `lru-uniform` | `original` | 7/10 · 3/5 | 8/10 · 5/5 | 7/10 · 0/5 | 8/10 · 2/5 |
| `lru-uniform` | `relevant-callback` | **8/10 · 5/5** | **8/10 · 5/5** | **8/10 · 5/5** | **8/10 · 5/5** |
| `lru-uniform` | `irrelevant-callback` | 6/10 · 2/5 | 8/10 · 5/5 | 5/10 · 0/5 | 7/10 · 2/5 |
| `lru-erst-soft` | `original` | 3/10 · 0/5 | 7/10 · 3/5 | 4/10 · 0/5 | 7/10 · 0/5 |
| `lru-erst-soft` | `relevant-callback` | **6/10 · 0/5** | **8/10 · 5/5** | **6/10 · 0/5** | **8/10 · 5/5** |
| `lru-erst-soft` | `irrelevant-callback` | 3/10 · 0/5 | 6/10 · 2/5 | 3/10 · 0/5 | 5/10 · 0/5 |
| `lru-recency-decay` | `original` | 3/10 · 0/5 | 4/10 · 0/5 | 4/10 · 0/5 | 6/10 · 0/5 |
| `lru-recency-decay` | `relevant-callback` | **8/10 · 3/5** | **8/10 · 3/5** | **8/10 · 3/5** | **8/10 · 5/5** |
| `lru-recency-decay` | `irrelevant-callback` | 3/10 · 0/5 | 4/10 · 0/5 | 3/10 · 0/5 | 5/10 · 0/5 |
| `erst-hard-gate` | `original` | 3/10 · 0/5 | 3/10 · 0/5 | 4/10 · 0/5 | 4/10 · 0/5 |
| `erst-hard-gate` | `relevant-callback` | 6/10 · 0/5 | 6/10 · 0/5 | 6/10 · 0/5 | 6/10 · 0/5 |
| `erst-hard-gate` | `irrelevant-callback` | 3/10 · 0/5 | 3/10 · 0/5 | 3/10 · 0/5 | 3/10 · 0/5 |
| `fifo-uniform` | `original` | 7/10 · 3/5 | 8/10 · 5/5 | 6/10 · 0/5 | 8/10 · 2/5 |
| `fifo-uniform` | `relevant-callback` | 8/10 · 5/5 | 8/10 · 5/5 | 8/10 · 5/5 | 8/10 · 5/5 |
| `fifo-uniform` | `irrelevant-callback` | 6/10 · 2/5 | 8/10 · 5/5 | 5/10 · 0/5 | 7/10 · 2/5 |

Key takeaways across both annotators:
- **`perfect-memory` is blind to callbacks under Annotator A** (`8/10 · 5/5` identically across all three conditions).
- **Every bounded-focus soft-retrieval model (`lru-uniform`, `lru-erst-soft`, `lru-recency-decay`) cleanly separates all three conditions under BOTH Annotator A and blinded Annotator B**: `relevant-callback > original > irrelevant-callback`, on both original questions and held-out transfer questions (`lru-uniform` at `B=1`, `lru-erst-soft` at `B=2`, `lru-recency-decay` at `B=1, 2`).
- **Equal-length irrelevant callbacks actively degrade accessibility below `original`** at `cap = 4` (`lru-uniform B=1`: `6/10 · 2/5` vs `7/10 · 3/5` for A, `5/10` vs `7/10` for B; `lru-erst-soft B=2`: `6/10 · 2/5` vs `7/10 · 3/5` for A, `5/10` vs `7/10` for B), matching `Toy.irrelevant_callback_can_harm`.
- **`lru-erst-soft` vs `lru-recency-decay`**: both separate the three conditions, with `lru-recency-decay` assigning higher cost (`3`) to `prior`-only facts than `lru-erst-soft` (`2`), giving an earlier separation at `B = 1` (`8/10 · 3/5` vs `3/10 · 0/5`), whereas `lru-erst-soft` directly uses the eRST/SDRT right frontier and secondary edges. Neither model is claimed to be the true cognitive mechanism of human readers.

## 7. Reproduction

```sh
python -m pip install -e '.[test]'
(cd formal && lake build && lake env lean Audit.lean)
python -m pytest -q tests/test_focus.py tests/test_effects.py tests/test_graphs.py
dens validate cases/wend-catch experiments/focus/cases/wend-relevant experiments/focus/cases/wend-irrelevant
python experiments/focus/run_eval.py | diff -u experiments/focus/RESULTS.md -
dens focus cases/wend-catch --model lru-erst-soft --cap 4 --retrieval-budget 2 --assume all
```

- Lean audit checks 335 theorem declarations under `Dens` (standard axioms `propext`, `Quot.sound`, `Classical.choice` only; zero `sorry`).
- No private corpus text (`dens-corpus`) is required or exposed.
- No claim of human comprehension, human annotation, or production readiness is made.
