# The first response, verbatim: PR #1 and Codex's summary

*Origin: Claude chat, asked at 10:07am, Wednesday 30 December 2026. Filed unedited. The drawing was shown inline and is a static
SVG here. Context and later corrections are in [README.md](README.md).*

---

Here is the skate sequence as the repo's data records it, with each arc running from an explanation back to what it explains. The drawing follows.

![Skate sequence: which lines explain earlier ones](01-skate-links.svg)

**It has found some smart things about particular passages, but it isn't yet a type-and-effect system for a reader's mind.** The insight comes from careful annotation; the formal machinery mostly does bookkeeping on it.

**I couldn't review the Codex work.** Its branch and commit `28cb456` aren't on GitHub, and there's no Lean in either repo. The findings and ledger you read are from PR #1, an earlier Claude session. I ran that code, and its tests pass.

## What's smart
- **Skate (drawn above):** six of the nine links land in the last nine lines, once warmth is introduced. The currents are shown only as an obstacle, though the source paper suggests they also bring the eggs oxygen.
- **Clownfish:** the film explains why corals bleach, then says the anemone "also" bleaches. It never says that anemones host the same algae.
- **Wend:** the tutorial prints `'sometimes'` and `'never'`, then paraphrases them where the reason should be. This is the most reusable finding for LLM prose.

## What's going through the motions
- **eRST does almost nothing.** I scrambled every eRST label in all 15 cases, then deleted the parses. What the modelled reader could infer never changed.
- **The false "so" wasn't discovered.** ChatGPT caught it during drafting, an annotator marked it "contradicted", and the tool reports that mark.
- **The reader has perfect memory.** I put 200 filler units after every line in three cases, and no answers changed. One reason Wend needs was last given at least 47 lines before the passage, yet it counts as freely available.
- **It doesn't separate good from bad density.** By my rough count, Wend has 4.2 links per 100 words, against 2.7 for the skate. The graphs differ in detail, so don't rank them, but your "slop" example doesn't come out thinner.
- **It can reward over-explaining.** The Wend rewrite went from 3 to 10 of 10 on reasons stated outright, but is 56% longer. It was scored on the questions it was built from. In the small test with LLM readers, implied reasons worked as well as stated ones.

## Codex's claims, judged from its summary only
- **"How true" theorem:** PR #1 already stores facts and reasons separately. Proving you can add a reason without adding a fact may just restate that setup.
- **Quantale:** this holds for any transition relations, as your own note says, so it tells you nothing specific about discourse.
- **Left regular band:** this normally means repeating something later has no effect. If so, it rules out reminders and callbacks, which good writing depends on.

## What would make it useful
1. **Give the reader limited memory.** Facts fade, mentions refresh them, and questions stay open until answered. Order and distance would then matter.
2. **Let eRST control that memory.** Veins Theory and SDRT's right-frontier constraint both use discourse structure to predict what is still accessible. That would give the parse a real job.
3. **Show writers margin notes, not IDs:** "pays off line 11", "never used", "reason last seen 70 lines ago".
4. **Test it on people.** Check that it separates passages you admire from ones you find empty, before proving more theorems.

To check the Lean, I need you to push `research/explanatory-effects` or attach the Git bundle. I'd look first at whether its theorems could have failed.

Should I prototype the limited-memory reader on Wend and the skate next? It's the quickest test of whether the core idea works.
