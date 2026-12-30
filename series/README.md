# Blue Planet III: every sequence in six episodes

104 sequences, one entry each, in our own words with times. One annotator covered all six episodes. A second did episodes 2
and 5 without seeing the first. How to read an entry, and what the strengths mean, is in
[runbook/sequence.md](../runbook/sequence.md).

**Agreement** (κ, between two sessions of one model, on the 37 sequences both had): strength .81 and .82; two or more links
chained, or not, .84 and .74; which levels are involved .73 and .75; kind of reveal .54 and .81. They put the moment of the
mechanism within 30 seconds of each other in 22 of 25 sequences. The second annotator cut the episodes finer (47 sequences to
37), and the kind of reveal is the least reliable field.

## How much is explained

| Strength | 0 none | 1 a bare reason | 2 one link | 3 links chained | 4 a chain across three or more levels |
|---|--:|--:|--:|--:|--:|
| Sequences | 14 | 14 | 41 | 26 | 9 |

About a third of the series (35 of 104) reaches 3 or more. A blue-chip documentary is not wall-to-wall explanation, and the
strong passages stand out against a good deal of spectacle.

**When the mechanism comes.** After the thing it explains in 42 sequences, with it in 25, before it in 13. In 24 there is
nothing to place.

## The strongest nine

| | Time | What | What it leaves as a black box |
|---|---|---|---|
| e01s15 | 43:24 | Clownfish and their anemone in a heatwave | what makes the algae harmful |
| e03s05 | 13:45 | Winter storms to plankton to feeding crabs | how so many crabs keep together (said openly) |
| e03s08 | 26:16 | An octopus hunting on land as the pools dry | how it gets oxygen, in water or out |
| e04s11 | 36:31 | Urchins wearing shells where the kelp has gone | what the light does to an urchin |
| e04s12 | 40:07 | Puffins bringing chicks a fish they can't swallow | why the parents keep doing it |
| e05s11 | 26:06 | Microbes turning methane into rock | the chemistry |
| e05s14 | 32:06 | A skate laying on a warm volcano | how she finds it |
| e06s11 | 35:01 | Humpbacks, whaling, ice and krill | why krill need the ice |
| e06s13 | 42:22 | The dolphins that fish with people | how the partnership began |

**Every one stops at a black box, and none opens all of its links.** The strong passages choose which link to open and let the
rest go. The brief supposed that density meant many disclosed links. This looks more like a chain with one end in plain view.

## Which kinds of explanation

| Asks | Sequences | | Reaches | Sequences |
|---|--:|---|---|--:|
| what is it for? | 42 | | physical conditions | 51 |
| how does it work? | 42 | | behaviour, ecosystem | 48 each |
| how does it develop? | 4 | | physiology | 32 |
| **how did it evolve?** | **2** | | **molecules and cells** | **7** |

This goes against the starting idea that the series gets its force from biochemistry and evolutionary history. What it
connects is behaviour with physical conditions and the ecosystem. "What it's for" is common; the history that made it so is
almost never told.

**Hedging.** 25 of the 76 sequences that explain something mark any uncertainty.

## Connectives don't show where the explanations are

Over 103 sequences with enough speech, against the annotators' strength:

| | Rank correlation | p |
|---|--:|--:|
| Length in words | .53 | .0002 |
| "Because"-type connectives, count | .27 | .006 |
| The same, with length held constant | **−.03** | .77 |
| The same, per 100 words | .19 | .06 |
| Causal links in the annotation, length held constant | .86 | .0002 |

26 of the 35 strongest sequences contain at most one such connective. The last row shows only that the annotation hangs
together, because the same annotator recorded the links and the strength.

Rerun: `DENS_CORPUS=… python experiments/series/surface_vs_strength.py`.

## Limits

One annotator for four of the six episodes, and both are sessions of one language model. They worked from subtitles and
scene notes and saw no pictures, so anything explained by the image alone is missed. This was a pass for finding and
comparing sequences. Only two have been checked against the science ([FINDINGS](../docs/FINDINGS.md)).
