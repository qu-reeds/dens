# Is the explanatory-effects work doing anything? (30 December 2026)

**Origin: Claude chat, 10:07am to 10:31am, Wednesday 30 December 2026.** Louis asked for help making sense of what had been built,
and whether it was smart or useful rather than going through the motions. When Codex's branch was pushed he asked for the critique to
be redone against the implementation. The two answers are filed here as they were given, at his request.

| file | what it is |
|---|---|
| [01-response-verbatim.md](01-response-verbatim.md) | the first response, verbatim: PR #1, and Codex's work from its summary only |
| [01-skate-links.svg](01-skate-links.svg) | the drawing in it, as a static copy |
| [02-response-verbatim.md](02-response-verbatim.md) | the second response, verbatim: [PR #3](https://github.com/qu-reeds/dens/pull/3) at `28cb456`, read directly |

**Status: advisory.** Nothing in the instrument changes by filing this. Limited focus is a proposal, and what it says about readers
is a conjecture.

## The questions, in short

1. What was done, and what does it show? The aim is something like a type-and-effect check on discourse, modelling a reader's mind
   and the inferences they can make, that helps with writing and isn't only annotation.
2. What does the calculus establish beyond the Python instrument, what follows from its definitions, and what does it exclude? Does
   eRST change what a reader can derive? Can it find a worthwhile edit that its questions didn't anticipate? What should come next?

## What the verbatim text omits

Progress notes between the tool calls are left out. The first response's drawing was an inline widget. Its labels and arcs are
unchanged, and its colours are fixed for a light background. The words are unchanged.

## Where the second response revises the first

The first is left as given.

1. **"How true"** was called a possible restatement of the setup. The proof does follow from the definitions, but the rule that only
   an entailment may introduce a fact is a substantive choice.
2. **The false "so"** rested on an annotator's mark in PR #1. PR #3 adds a countermodel.
3. **Letting eRST control memory** did badly as a hard gate: it blocked the skate reveal.
4. **The left regular band** was a guess about what the term meant. PR #3 proves it in that sense.

## What to know before relying on these

- **The Lean was read and not compiled.** The Python port of the checker is a second reading of the same source, not a Lean build.
- **The probe scripts are not filed.** The ablations, the question-free search, the reuse distances and the 671,453 traces can't yet
  be rerun from this repository.
- **Those probes were exploratory.** Their scoring was chosen after seeing the cases, by a session of the same family of models that
  annotated them.
- **Distances are upper bounds.** The maps record where something is disclosed, and don't reliably record later mentions.
- **Veins Theory was implemented from memory**, not checked against the paper.
