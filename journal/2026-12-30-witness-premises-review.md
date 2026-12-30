# Do the witness premises earn their conclusions? A review

**Date:** 30 December 2026\
**Status:** review of an exploratory line of research. The calculus is confirmed, and one experimental claim is narrowed.\
**Follows:** [Can explanatory witnesses become premises?](2026-12-30-witness-premises.md), which is left as written.\
**Read:** `research/witness-premises` at `0a5506ee`, and its base at `28cb456b`.\
**Reviewer:** a Claude Opus 5.6 session that wrote none of this work. It shares a model family with the annotators and drafters, so it
is independent of the authorship and not of their habits.

## What holds

- **The proofs.** A clean build with warnings as errors passes. The audit covers 411 declarations and finds only the three standard axioms.
- **The records.** `compare.py`, `slices.py` and `receipt.py` reproduce their committed files byte for byte. All 183 tests that need no corpus pass.
- **The original engine is untouched.** `embed_run` proves that rules without witness premises run as before. It covers runs and
  not height-bounded layers. On 750 random theories without witness premises, both checkers also gave the same heights at every prefix.
- **Python and Lean agree.** They agreed on 5,500 random theories. In 3,000 general ones a rule with a witness premise fired only 29 times,
  so the evidence rests on 2,500 built to chain witnesses: one fired in 1,179, and at height three or more in 546. A smaller version is now a test.
- **Inertness is the useful result.** In the first engine, recording a reason for a known claim never enables a later step. That is
  proved for every continuation, with its two boundaries.

## What the theorems do not say

**1. No probe shows an independent need for its witness.** `capEnrichedAtFixedFacts` and its two instances show that a rule which
*demands* a witness cannot fire without it. They don't show that the conclusion needed it. In
[ProbeModels](../formal/Dens/ProbeModels.lean), under the discharged models:

- `c_pub_year_collides` follows from `p_same_pub_year` alone. The soundness proof never uses its witness hypothesis.
- the meaning given to `R_hop` is, word for word, the meaning of the `c_layout` it unlocks, so the witness supplies the whole
  conclusion by stipulation;
- the meaning given to `W_fd_banana` is that of its own premise `c_row_table`.

This file checks all three:

```lean
import Dens
open Dens.Witness Dens
example : WendPubYearProbe.holds "p_same_pub_year" → WendPubYearProbe.holds "c_pub_year_collides" := by
  rintro ⟨a, b, h, k⟩; exact ⟨a, b, Taxi.jan, h, by simp [WendPubYearProbe.pubYear, k]⟩
example : BananaProbe.wHolds BananaProbe.rHop = BananaProbe.holds "c_layout" := rfl
example : BananaProbe.wHolds BananaProbe.wFdBanana = BananaProbe.holds "c_row_table" := rfl
```

So the gain is one of *access*, set by whoever writes the rule. That may be the right model of a reader who needs the reason in hand.
It is a modelling choice and not a discovery about collisions. A stronger probe would have a conclusion that fails in some model of
the facts and holds once the witness's content is added.

**2. A claim can explain itself.** `W_fd_banana` has `c_entry` among its premises and as its conclusion. Nothing in the kernel forbids
that, and `explains c_entry` is then satisfied. The rule works here only as a named token. Case files allow such loops too.

## What the drafting experiment does not show

The receipt reports 7/7 against 4/7 on Wend and 8/8 against 6/8 on the banana table, for drafts written with and without suggestions.
The arithmetic is right. It doesn't measure transfer or question-independent discovery.

- **The brief very probably carried the answers.** The code never reads `Q`. But its key-collision items need a schema supplied by hand.
  With the schema in the branch's own test, the miner reports that `file_year` alone and `file_month` alone still collide. Those are the
  two reserved probes, and the guided draft states both in its fourth sentence, where the tags count them as premises. The briefs as sent
  were not kept, so this is an inference. The published command `dens suggest cases/wend-catch --brief` takes no schema and
  prints no such item.
- **Some of the gap is the scoring.** The ordinary banana draft scores 6/8 as tagged and 7/8 once the transfer rules are offered, as the
  receipt says. It also prints the pair that refutes the dependency: rows 13 and 14 emit the same word and go to 1 and 2. Tag that line
  `W_fd_banana` as well and it scores 8/8. So that last point is one annotator's judgement. On Wend, tagging the
  ordinary draft's sixth line with `W_key_inj` changes nothing. It gains both probes only if the two shared-date facts are added
  too, and the text doesn't state those. The Wend gap is real content.
- **The blinding can't be checked.** The prompts are not in the repository. The tagged files name their arms in their headers, so the tagging
  was probably not blind. There is one draft in each arm and no contract. Treat it as exploratory.

What survives is narrower and still useful: given a schema, the miner finds minimal keys and concrete collisions, and a writer
handed them can fit them into the same length.

## What would settle it

Freeze the questions, briefs, schema and tagging rules in a [contract](../experiments/CONTRACT-TEMPLATE.md). Have the schema written by someone who hasn't seen the
probes, and the drafts tagged blind to arm, by two annotators. Use several drafts in each arm.

## How it was integrated

The proofs, code, records and journal entry are unchanged. CI now builds `wreplay`, runs its tests and regenerates its receipt. This engine and
the bounded-focus one stay separate. The left-regular law proved here is a law of *this* engine, where nothing is forgotten.
