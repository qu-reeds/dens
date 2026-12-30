# Which graph was each annotator's map written against?

**Date:** 30 December 2026. **Status:** measured here, exploratory. **Follows:**
[the focus-retrieval review](2026-12-30-focus-retrieval-review.md) and [the artifact entry](2026-12-30-explanation-artifact.md).

**Believed:** `M.b` belongs with `D.b`. The [handoff fixture](../docs/ARTIFACT-HANDOFF.md) said so, and the focus evaluation loads them together.
**Found:** in the original cases that is false. It is the mismatch the fixture was written to catch.

## Evidence

Read from the committed files, by comparing each map's entries and notes with the edge that each graph gives the same id.

| Case | `M.b` was written against | Deciding entry |
|---|---|---|
| `wend-catch` | `D` | `m28`: `r32` → `R_needs`, "e35-e37 are given as the reason for e34". In `D.b`, `r32` joins units 31 and 32 |
| `bp3-e01-clownfish` | `D` | `m25`: `r22` is winds to cooler water. In `D.b`, `r22` is an evaluation |
| `bp3-e05-skate` | `D` | `m21`: `r33` is an "if". In `D.b`, `r33` is `causal-cause` |
| focus callbacks, relevant and irrelevant | `D.b` | `R_needs` is on `r36`: `explanation-evidence` in `D.b`, `joint-sequence` in `D` |

In the `mibz2` cases the two graphs agree on every edge that `M.b` uses. So do `D` and `D.a` for every `M.a`.

The three original files now record their graph, and so does `M.json` in `wend-catch`. The two focus files are unchanged, and migrate as unbound
drafts.

## What it affects

The focus evaluation compares three versions under annotator B. For the original it read `M.b` with `D.b`, so that arm was wrong. The two
callback arms were right. Repeated for the original with `M.b` on `D`, and `D.b` used only for retrieval costs (capacity 4, Python engine, no Lean):

| Model, budget | Original as recorded | Original corrected | Relevant callback | Irrelevant callback |
|---|---:|---:|---:|---:|
| `lru-erst-soft`, 1 | 4, 0 | 4, 0 | 6, 0 | 3, 0 |
| `lru-erst-soft`, 2 | 7, 0 | 8, 2 | 8, 5 | 5, 0 |
| `lru-uniform`, 1 | 7, 0 | 8, 2 | 8, 5 | 5, 0 |

Each cell gives the frozen questions answered, then the held-out ones.

- **Still holds in these cells:** the relevant callback beats the original on held-out questions at the last two settings, and the irrelevant one is worst.
- **No longer holds:** at those two settings the relevant callback *ties* with the original on the frozen questions under annotator B. The
  entry, the review and `tests/test_focus.py` have it strictly ahead.

Annotator A's results aren't affected. An independent reviewer repeated the evaluation for all six models at budgets 0 to 4: of the earlier review's 16
comparisons, the relevant callback comes first in 14 and not 16. The two losses are the ties above. Lean wasn't run on the corrected arm.

The recorded results are left as they were and still regenerate. Since `M.b` now records its graph, the evaluation script and the test drop that
record on purpose to reproduce the pairing they were made with.

## What changed in the instrument

A map now carries the digest of its graph and what each edge it uses was. Where an annotator's map could belong to either of two graphs, migration leaves
it unbound and doesn't choose. The recorded analyses of the example projects came out the same: only digests, bindings and provenance moved.
