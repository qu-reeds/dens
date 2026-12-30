# dens

[Documentation](https://qu-reeds.github.io/dens/) · [New text walkthrough](docs/site/getting-started/index.md) · [Cases](docs/site/cases.md) · [Model](docs/site/model.md) · [Research journal](journal/README.md)

**dens compares the connections a text presents with the evidence behind them.** It keeps a passage’s
[eRST](https://aclanthology.org/2025.cl-1.3/) discourse graph separate from an account grounded in code, runs or papers.
Mapping one to the other reveals what a reader could infer at each point, which “so” lacks support and which reasons
were left out. You can also [plan and check a draft](docs/site/construct.md) against the same account.

## Analyse a new text

Use Python 3.11+ and an **editable** install so packet generation can find the checkout’s [runbook](runbook/README.md).
Use a POSIX shell at the repository root.

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install -e .
```

**You segment the text.** Keep the original and put one elementary discourse unit (usually a clause) per line.
**dens** checks that each unit occurs in the source, writes numbered units to `case.json` and assembles a self-contained eRST prompt.

```bash
mkdir -p work/lamp
printf '%s\n' 'The counter reached 8, so the lamp lit.' > work/source.txt
printf '%s\n' 'The counter reached 8,' 'so the lamp lit.' > work/lamp/edus.txt
dens units --source work/source.txt --edus work/lamp/edus.txt --case work/lamp
dens packet discourse work/lamp > work/discourse.md
```

**A person or LLM annotates.** Give only `work/discourse.md` to a fresh session. Save its bare JSON as `work/D.a.json`.
For an offline replay, the first line below supplies an example answer. Skip that line for a real response.
**dens** checks structure and signals. Repair errors before adopting the graph.

```bash
cp examples/lamp/D.json work/D.a.json
dens check-d work/lamp work/D.a.json &&
  cp work/D.a.json work/lamp/D.json
```

**You ground and map.** Check the [toy circuit](examples/lamp/circuit.py) independently. Record the audience, claims,
relations and evidence (`U`), then freeze questions (`Q`). Give the generated map packet to an annotator to
link units and discourse edges to U (`M`). The copies below replay those choices for this sentence only.

```bash
python examples/lamp/circuit.py
cp examples/lamp/audience.json examples/lamp/U.json examples/lamp/Q.json work/lamp/
dens validate work/lamp
dens packet map work/lamp > work/map.md
cp examples/lamp/M.json work/lamp/M.json
dens validate work/lamp
```

**dens computes the results.** The audit reports `r1 causal-result warranted switch`. At the second unit
the question becomes licensed. Dropping the relation in the stress test loses that answer.

```bash
dens audit work/lamp
dens timeline work/lamp
dens why work/lamp why
dens profile work/lamp
dens stress work/lamp
```

For your own passage use a fresh directory and replace **all** sample annotations. For research, collect two independent
D files, check each, run `dens agree` before adjudication, and get a blind map review after the gap pass.
Follow the [annotation protocol](runbook/README.md). Keep protected text and packets private.

To write from a graph, run `dens plan cases/wend-catch`, tag a draft, then run
`dens verify cases/wend-catch experiments/construct/wend-catch.v2.dens.md --planned` on the supplied example.
Strip tags with `dens plain` and have another annotator analyse the prose independently. Verification trusts the tags.

## Checked inferential effects

The [Lean extension](formal/README.md) checks when a reason for an already accepted
claim becomes available. Try the [four passage results](experiments/effects/RESULTS.md)
or the [research journal](journal/2026-12-30-checked-effects.md). Only the new
`dens effects` command requires Lean.

## Two drafts from the pilot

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

## Build and test

Run `python -m pip install -e '.[test]'` and `python -m pytest` for the instrument.
With uv and just, run `just docs-serve` for a local preview or `just docs-check` for the strict build and walkthrough tests.
See [site maintenance and Pages setup](docs/SITE.md).

## What is here

| | |
|---|---|
| [docs/FINDINGS.md](docs/FINDINGS.md) | the comparative pilot: three settings, and what held up |
| [docs/JOURNAL.md](docs/JOURNAL.md) | what the instrument establishes, what it can't, what was changed along the way, what to do next |
| [docs/METHODOLOGY.md](docs/METHODOLOGY.md) | the layers, the correspondence rules, every measure |
| [docs/PARSERS.md](docs/PARSERS.md) | which parts of eRST can be parsed automatically, and how well |
| [docs/PREREGISTRATION.md](docs/PREREGISTRATION.md) | predictions written before annotation |
| [docs/ARTIFACT-SPEC.md](docs/ARTIFACT-SPEC.md) | versioned `dens.project.v1` explanation project artifact and `dens.analysis.v1` receipts |
| [docs/PIPELINE.md](docs/PIPELINE.md) | executable annotation pipeline from prose or timed subtitles into validated artifacts |
| [runbook/](runbook/README.md) | the annotation guidelines, one self-contained prompt for each stage |
| [cases/](cases) | the annotated texts, with their evidence and runnable checks |
| [projects/](projects/README.md) | reproducible `dens.project.v1` example projects (mibz2 drafting sequence and complete Blue Planet III episode) |
| [series/](series/README.md) | all six episodes of Blue Planet III, sequence by sequence |
| [experiments/](experiments) | parser, connectives, series, robustness, readers, construction |
| [skills/dens/](skills/dens/SKILL.md) | the writing skill for coding agents: copy the folder to an agent's skills directory to use it elsewhere |
| [src/dens/](src/dens) | the package |

The research programme this belongs to is set out in
[MANIFEST-DENSITY-RESEARCH-BRIEF.md](MANIFEST-DENSITY-RESEARCH-BRIEF.md).

## What it isn't

It isn't a slop detector, and it gives no single density score. A result is relative to a stated audience and a set of questions.
The annotators so far are language models, and no human reader has been tested.

Documentary narration is protected, and none of it is in this repository. Those cases have times, lengths, hashes and
structure here, and their text is in a private corpus.

See the [research journal](journal/README.md), starting with the [original research brief](journal/2026-12-29-manifest-density.md) and [inferential effects and ‘how true’](journal/2026-12-30-inferential-effects.md).
