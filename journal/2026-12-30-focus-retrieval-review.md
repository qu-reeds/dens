# Does bounded focus show that callbacks help? A review

**Date:** 30 December 2026\
**Status:** review of an exploratory line of research. The calculus is confirmed, one checker defect is fixed and two experimental claims are narrowed.\
**Follows:** [Persistent knowledge, working focus, callbacks, and soft attachment costs](2026-12-30-focus-retrieval.md), which is left as written.\
**Read:** `research/focus-retrieval` at `c1dfc237`, and its base at `28cb456b`.\
**Reviewer:** a Claude Opus 5.6 session that wrote none of this work. It shares a model family with the annotators, so it is independent of the
authorship and not of their habits.

## What holds

- **The proofs.** A clean build with warnings as errors passes. The audit covers 335 declarations and finds only the three standard axioms.
- **The records.** `run_eval.py` reproduces `RESULTS.md` byte for byte, and its data equals `results.json`. All 182 tests that need no corpus pass.
- **Focus can't make a false claim true.** `focus_truth_sound` holds for any capacity, budget and cost. Dropping the recalls from an accepted run
  leaves a run of the first engine.
- **Order matters here.** Repeating a passage can change what follows, and a needless callback can push out a premise. Both have small
  checked examples. This is a real departure from the first engine, where repetition does nothing.
- **The failed assumptions are kept,** and the fourth is the most useful: ids shared by two annotators' graphs are not the same edges.
  It is now an [acceptance fixture for the portable artifact](../docs/ARTIFACT-HANDOFF.md).

## What was wrong in the code

**A step left over when the rounds ran out was reported as rejected.** With `--height-budget 1`, a step that needed a second round was
recorded as failing its retrieval cost. Lean accepts that step, so the comparison stopped with a disagreement in 64 of 500 random
passages, and in 481 of 500 with no rounds. It is now reported as `height budget` and isn't sent as a failed attempt. The same 2,000 runs, at 0, 1, 3 and 60 rounds,
all agree. No recorded result used so small a budget, and none changed.

**The rounds restart at every unit.** In `dens effects` the budget limits the height of a whole argument. Here it limits the work done at one unit, with earlier
conclusions taken as given. So `perfect-memory` matches the first engine when the budget isn't binding, and not always otherwise: with a
budget of one it reached further in 111 of 400 random passages. That is a defensible choice and is now documented and tested. `zeroCost_run_iff` is about explicit runs and doesn't cover it.

## What the experiment does not show

**1. The held-out questions share their targets with the callbacks.** The five relevant callbacks recall premises of `R_same`, `R_over`, `R_never`, `R_all`
and `R_miss`, each just before the step that needs them. Every held-out question has at least one of those five in its goal. So the wording was held out and
the derivations were not. Callbacks, questions, second annotations and results also entered Git in one commit, so nothing shows which came first.

**2. The three-way ordering is overstated.** The entry says every soft model separates relevant, original and irrelevant callbacks, under both annotators and on both question
sets. In the four settings it names, the full ordering holds in 8 of 16 comparisons. The other eight tie the original with the
irrelevant version. For `lru-recency-decay` under annotator A it never holds. Sometimes the irrelevant version beats the original. The entry
discusses only `lru-uniform` at capacity 1. The tables also have, among others:

| Annotator A | Relevant | Original | Irrelevant |
|---|---|---|---|
| `lru-recency-decay`, capacity 4, budget 4 | 8/10 · 5/5 | 7/10 · 3/5 | **8/10 · 5/5** |
| `lru-uniform`, capacity 6, budget 1 | 8/10 · 5/5 | 7/10 · 3/5 | **8/10 · 5/5** |

In the capacity sweep it also happens for `lru-erst-soft` at 8, `lru-uniform` at 5 and `fifo-uniform` at 1, 5 and 6. What does hold in all 16 is that the relevant version beats both others. Since the callbacks restore the premises the goals need, that is
close to what the definitions guarantee.

**3. Lean checks the steps and not the costs.** Which units are on the right frontier, and so what each recall costs, is computed in Python and taken as given.
It is also read off the finished tree. A reader at unit 12 doesn't yet have the spans that close at unit 30.

**4. "Permanently blocked" means at every budget, not whatever the text does.** On the small Lean slice, recalling `p_fixed` opens the hard gate for
`R_same`. On the full `wend-relevant` passage it doesn't at the capacity of four used in the tables, because `c_free` is still off the frontier.
At capacity six or eight it does. So the gate can be opened by a callback and enough capacity, and the original comparison with the soft cost stands at capacity four.

**5. Agreement between trees is measured on final answers.** By that measure one of 20 skate settings differs. By the links finally used, three do. On Wend none does either way.

## What would settle it

Freeze the callbacks, settings and questions in a [contract](../experiments/CONTRACT-TEMPLATE.md), with some questions whose goals no callback touches. Those should *not* improve. Then test readers.
Which capacity or budget describes a person is unknown, and nothing here estimates it.

## How it was integrated

The proofs, results, stimuli and journal entry are unchanged. The code changes are the two above. CI builds `focus-replay` and runs its tests, which regenerate the
receipt. [The two extensions share no algebra](../formal/README.md#two-extensions-that-dont-share-an-algebra), and nothing here combines them.
