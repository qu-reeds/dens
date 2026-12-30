# dens
Analysis of density of inferential connections

See the [research journal](journal/README.md), starting with the [original research brief](journal/2026-12-29-manifest-density.md) and [inferential effects and ‘how true’](journal/2026-12-30-inferential-effects.md).

**A research instrument for telling an explanation from something that only sounds like one, and for writing the first kind.**

"So", "because" and "which means" are cheap. A sentence can use them where nothing follows, and a page can hold a real
reason and never say it. Both read smoothly. `dens` keeps two graphs of a passage apart and compares them:

- **what the text presents as connected**: its discourse structure, in
  [eRST](https://aclanthology.org/2025.cl-1.3/), unaltered;
- **what is connected**: claims and typed relations (causes, entailments, motives…), each with evidence and a status,
  taken from code, runs and papers and never from the text itself.

From the two it works out what a reader could infer at each point, which "so" has nothing behind it, which reasons were left
out, and which rival explanations are still standing. The same graph can be run the other way, to plan a passage and check
that a draft carries what it was meant to.

## Checked inferential effects

The [Lean extension](formal/README.md) checks when a reason for an already accepted
claim becomes available. Try the [four passage results](experiments/effects/RESULTS.md)
or the [research journal](journal/2026-12-30-checked-effects.md). Only the new
`dens effects` command requires Lean.

## An example

Two drafts of one social post about a decompression library, from [the pilot](docs/FINDINGS.md):

> mibz2 can pack the next retained row's index and a dictionary code for the word into one 32-bit integer, **so each hop
> writes a whole word**

> mibz2 can pack its dictionary code and the next row's index into 32 bits **so more entries fit in cache**

The same shape, with one connective and one causal relation each, so nothing on the surface tells them apart. In the code, a hop writes a whole word because a table
entry stands for the whole journey between two rows. It would do so unpacked, and we ran it both ways. Packing buys space. The first
"so" is false and the second is true.

```
$ dens audit cases/mibz2-post9/v053            # first lines
r3       causal-result    contradicted    X_enable    'so' makes the packing the reason
$ dens audit cases/mibz2-post9/v062
r4       causal-result    warranted       R_fit
```

Three language-model readers were given the first draft and nine were given another draft or none. All three repeated the
false reason. None of the nine did.

## Start

```bash
pip install -e '.[test]'              # Python 3.11+, no dependencies
dens profile cases                    # every measure, every case
dens timeline cases/wend-catch        # what becomes available to a reader, and when
dens why cases/wend-catch q_pickup    # what one unanswered question lacks
dens plan cases/wend-catch            # what to say, and in what order
python -m pytest
```

To analyse another text, see **[docs/EXTENDING.md](docs/EXTENDING.md)**.

## What is here

| | |
|---|---|
| [docs/FINDINGS.md](docs/FINDINGS.md) | the comparative pilot: three settings, and what held up |
| [docs/JOURNAL.md](docs/JOURNAL.md) | what the instrument establishes, what it can't, what was changed along the way, what to do next |
| [docs/METHODOLOGY.md](docs/METHODOLOGY.md) | the layers, the correspondence rules, every measure |
| [docs/PARSERS.md](docs/PARSERS.md) | which parts of eRST can be parsed automatically, and how well |
| [docs/PREREGISTRATION.md](docs/PREREGISTRATION.md) | predictions written before annotation |
| [runbook/](runbook/README.md) | the annotation guidelines, one self-contained prompt for each stage |
| [cases/](cases) | the annotated texts, with their evidence and runnable checks |
| [series/](series/README.md) | all six episodes of Blue Planet III, sequence by sequence |
| [experiments/](experiments) | parser, connectives, series, robustness, readers, construction |
| [src/dens/](src/dens) | the package |

The research programme this belongs to is set out in
[MANIFEST-DENSITY-RESEARCH-BRIEF.md](MANIFEST-DENSITY-RESEARCH-BRIEF.md).

## What it isn't

It isn't a slop detector, and it gives no single density score. A result is relative to a stated audience and a set of questions.
The annotators so far are language models, and no human reader has been tested.

Documentary narration is protected, and none of it is in this repository. Those cases have times, lengths, hashes and
structure here, and their text is in a private corpus.
