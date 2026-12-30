# What can be parsed automatically, and what can't

Checked on 29 December 2026. The question for each part of an eRST graph was whether a program can be trusted with it, or
whether it needs the [annotation runbook](../runbook/README.md).

## What exists

**No published parser produces a full eRST graph.** An eRST graph has a primary tree, secondary edges that break the
tree, and signals tied to the words that carry each relation ([Zeldes et al. 2025](https://aclanthology.org/2025.cl-1.3/)).
The parts have separate tools, at different levels of maturity.

| Part of eRST | Best executable option | How good | What `dens` does |
|---|---|---|---|
| Units (EDUs) | [isanlp_rst](https://huggingface.co/tchewik/isanlp_rst_v3), GUM model | F1 95.5, published | Units are marked by hand and checked against the source. |
| Primary tree | the same | published, end to end: span 67.4, nuclearity 56.2, relation 49.6, all three 48.7 | `dens draft` makes a draft. The runbook makes the annotation. |
| Secondary edges | the baseline in the eRST paper; no released tool found | F1 .03 from predicted trees, .18 from gold trees, with label | runbook |
| Signals: connectives | `dens.signals`, a lexicon built from GUM | F1 .90 on GUM's test documents | `dens` detects them; the annotator decides what they mark |
| Signals: the other eight classes | none usable alone | – | runbook |
| Editing and viewing | [rstWeb 4](https://gucorpling.org/rstweb/info/) | – | `dens rs4` writes its format |

isanlp_rst's weights are licensed for non-commercial use (CC BY-NC 4.0). `dens` doesn't include or need them.

## Our own check of the parser

Published scores include the parser's own segmentation. To see how good the tree is when the units are right, we gave the
GUM model gold units for 28 documents in GUM's test set, 3,323 nodes. (Of the 32, two fail inside the parser, and two are
Reddit posts whose words GUM's public release replaces with underscores.)

| | Span | Nuclearity | Relation | All |
|---|--:|--:|--:|--:|
| isanlp_rst, gold units | .74 | .61 | .54 | .52 |
| Always branch right | .08 | | | |

By genre, all three together: academic .64, biography .63, how-to guides .63, interview .58, fiction .45, conversation .34.

By relation, the classes this project depends on are among the weakest:

| | purpose | contingency | elaboration | causal | explanation |
|---|--:|--:|--:|--:|--:|
| F1 | .81 | .71 | .65 | .40 | .34 |
| Share of the real ones it finds | .81 | .75 | .67 | .37 | .32 |

So the parser gives a usable first draft of the tree's shape, and misses about two in three causal and explanatory
relations. A measure of explanatory connection built straight on its output would mostly measure the parser. Rerun with
`experiments/parser_eval/parse_gum.py` and `score.py`.

**People don't agree fully on this either.** The eRST paper reports human agreement on labelled secondary edges of .22 at
first, and .41 after discussion.

## Connectives

`dens.signals` looks up a word or phrase, its position in the unit and what follows it, in counts taken from GUM's training
documents. The threshold was set on the training set.

| | Precision | Recall | F1 |
|---|--:|--:|--:|
| GUM dev | .84 | .93 | .88 |
| GUM test | .88 | .92 | .90 |

When it finds a connective it names the right class of relation 80% of the time.

**Detecting connectives is not detecting explanation.** Share of relations in GUM that carry a connective at all:

| contingency | causal | adversative | explanation | purpose | elaboration |
|--:|--:|--:|--:|--:|--:|
| .93 | .56 | .51 | .21 | .16 | .05 |

Four in five explanations are unmarked. Any score that counts "because" and "so" misses them, and that matters for
narration, which marks fewer still (see [FINDINGS](FINDINGS.md)).

## Segmentation

The rule segmenter behind `dens units` splits at sentence ends and before connectives. On GUM: precision .89, recall .44.
What it proposes is mostly right, and it misses more than half. It saves some typing and nothing more.

## Language models as annotators

Two fresh model sessions annotated each pilot text from the runbook, without seeing each other's work or the hypothesis.

| Text | Units | Span | Nuclearity | Relation |
|---|--:|--:|--:|--:|
| Skate nursery | 44 | .88 | .74 | .61 |
| Clownfish | 32 | .84 | .74 | .65 |
| Eelpout | 31 | 1.0 | .90 | .87 |
| Wend | 47 | .96 | .89 | .87 |
| Post 9, seven of the eight versions | 5–7 | 1.0 | 1.0 | 1.0 |
| Post 9, `v051b` | 5 | 1.0 | .75 | .75 |

This is agreement between two sessions of one model, so it measures how well the guidelines pin things down and not
whether they are right. Two things to take from it:

- Agreement on the primary relations is well above the parser's accuracy.
- **Secondary edges failed.** On the two texts where anyone marked one there were five between the two annotators, and none
  matched. The pilot's findings don't rest on them.
