# The second response, verbatim: PR #3 read directly

*Origin: Claude chat, asked at 10:17am, Wednesday 30 December 2026, after [PR #3](https://github.com/qu-reeds/dens/pull/3) was
opened at `28cb456`. Filed unedited. Context and later corrections are in [README.md](README.md).*

---

**PR #3 is better than I gave it credit for. Its real gain is one strict rule about explanation, not the algebra. It still can't represent a callback, and eRST still has no effect on what the reader can derive.**

I couldn't install Lean here, so I read the proofs but didn't compile them. I found no `sorry` or added axioms. I also rewrote the checker in Python from the Lean source: all 26 effects tests pass and the results file matches exactly.

## What I got wrong
- **"How true" isn't just a restatement.** The `howTrue` proof is short and follows from the definitions, but the rule behind it is a real choice. Only a logical entailment can introduce a new fact; a cause, motive or history can only explain something already accepted. So every causal explanation here is a "how true" effect.
- **The false "so" now has independent support.** Lean models a split layout that writes the same words without packing. That refutes necessity without relying on an annotator's label, though the model is hand-built from recorded data.

## What it establishes

| Result | My reading |
|---|---|
| Strict explanation rule | Substantive. In post 14, PR #1 silently inferred that shortcuts are slower on prose; PR #3 shows nobody said it |
| Several reasons kept for one fact | New; PR #1 kept only one |
| Bounded search matches its specification | Real, but it limits proof depth, not memory |
| Wend path model | Real, but covers 2 of the 22 entailments in the cases |
| Passages don't fit the proposed join | A useful negative result |
| Quantale | Generic to all relations, as the journal says |
| Repeats change nothing (`xyx = xy`) | Follows from a state that only grows |

## What it can't express
- **Callbacks:** replaying all 15 texts a second time changed nothing. Shuffling their lines never changed the final state either.
- **Competing explanations:** adding "currents bring oxygen" to the skate counts as pure gain. It puts no pressure on the warmth explanation.
- **Being misled, then corrected:** after the false "so", the reader's facts and links are the same as if it had never been said.
- **Growing significance:** this works one step at a time. The volcano's listed consequences stop at warm water and never reach the eggs. A copied reason with a new ID also counts as enrichment, unless you supply a rule for merging them.

## Does eRST matter?
**Not in PR #3.** I randomised labels and nuclearity 600 times, and every intermediate state was identical. Random trees gave the same result when disclosure positions were held fixed.

**Using it as a hard gate also fails**, which counts against my earlier suggestion. I tried a version of Veins Theory, written from memory. The tree then mattered, but it blocked the skate reveal itself, and the two annotators' trees disagreed on that case. eRST might work as a cost on reaching back, but not as a permission.

## Can it find an edit no question asked for?
**Yes, once.** PR #3 has no such feature, so I removed the questions and searched for small additions that explain facts already in the text.

In the clownfish sequence it found that **the coral's colour came from the algae**. No question covers this, and the script instead links bleaching to starvation. Combined with the missing anemone fact, it suggests:

> *The coral ejects them, and its colour goes with them. The clownfishes' anemone carries the same algae. It bleaches too.*

One fact now explains both bleachings. But the link was already in the annotator's graph, so this is selection, not discovery. The evidence was also read only as abstracts, and on Wend the search found nothing striking.

## My recommendation: add limited focus
Keep PR #3's state and add a small set of facts currently in mind. Mentioning a fact refreshes it, and a link can only be made when everything it needs is in focus.

I tested a toy version on 671,453 short traces and found no violations of these properties (evidence, not proof):
- Anything it accepts, PR #3 also accepts, so the soundness results should carry over.
- A passage that works for a small focus also works for a larger one. Each passage therefore has a **minimum focus it demands**, much like reuse distance in a cache.
- `xyx = xy` fails, so callbacks have an effect.

Distance alone doesn't separate good from bad: the maximum is 9 for Wend, 6 for the skate and 8 for Codex's rewrite. Wend does rely on more facts never restated in the passage: 7 by one annotator's map, 2 by the other's.

## The discriminating test
Use Wend's `'never'` explanation, which needs two facts: one last mentioned well before the passage, the other several facts earlier. Give people one of three versions:

1. **Original**
2. **Callback:** restate both facts just before the conclusion
3. **Control:** restate two irrelevant known facts at the same length

PR #3 assigns all three the same final state; I checked. Ask "why never?", then a transfer question.

- **Limited focus** predicts that 2 beats both 1 and 3, by more as the gap grows.
- **"Longer is clearer"** predicts that 2 and 3 both beat 1.
- **If all three tie at long gaps**, drop the focus idea.

It needs human readers, because the LLM readers scored 1.83 out of 2 on Wend with no passage at all. Until then, limited focus is a conjecture about readers.

Should I build this on a branch from PR #3, with the focus calculus in Lean and a question-free `dens suggest` command? The Lean would need compiling on your side or in CI.
