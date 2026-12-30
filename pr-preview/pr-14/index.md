# Inferential density

How much can a reader work out from a passage? That depends on the premises it gives and how it connects them. A single “so” can carry a conclusion or give two true statements a false connection.

dens checks those connections against evidence. [Analyse a passage](<https://qu-reeds.github.io/dens/pr-preview/pr-14/getting-started/index.md>).

[Blog](<https://qu-reeds.github.io/dens/pr-preview/pr-14/blog/index.md>)

Essays on explanation

[Research journal](<https://qu-reeds.github.io/dens/pr-preview/pr-14/research/#journal-and-proposals>)

Dated notes and results

## Two uses of “so”

Proof sheet · mibz2 post 9

 Versions on the proof sheet

Both  v053  v062

[v053](<https://qu-reeds.github.io/dens/pr-preview/pr-14/cases/mibz2-post9/#v053>)

> mibz2 can pack the next retained row’s index and a dictionary code for the word into one 32-bit integer, so<sup aria-hidden="true">1</sup> each hop writes a whole word

1 Contradicted

A hop writes a whole word because its entry stands for the whole walk. Separate the two values and it still does.

[v062](<https://qu-reeds.github.io/dens/pr-preview/pr-14/cases/mibz2-post9/#v062-published-wording>)

> mibz2 can pack its dictionary code and the next row’s index into 32 bits so<sup aria-hidden="true">2</sup> more entries fit in cache

2 Warranted

Packing makes each entry smaller. The same cache can hold more of them.

Both versions mark “so” as a causal result. See the claims and evidence in the [grounded graph](<https://qu-reeds.github.io/dens/pr-preview/pr-14/cases/mibz2-post9/#grounded-graph>).

## Work through a sentence

The [getting-started guide](<https://qu-reeds.github.io/dens/pr-preview/pr-14/getting-started/index.md>) takes a two-clause example from an unmarked sentence to an audited explanation.

1. [Segment the text](<https://qu-reeds.github.io/dens/pr-preview/pr-14/getting-started/#1-cut-the-passage>). You mark the units. `dens units` checks them against the source.
2. [Annotate the discourse](<https://qu-reeds.github.io/dens/pr-preview/pr-14/getting-started/#2-get-the-discourse-graph>). `dens packet discourse` writes an eRST prompt. You or an LLM fill it in, and `dens check-d` checks the structure.
3. [Ground the account](<https://qu-reeds.github.io/dens/pr-preview/pr-14/getting-started/#3-ground-the-account>) and [map the wording](<https://qu-reeds.github.io/dens/pr-preview/pr-14/getting-started/#4-map-wording-to-evidence>). You check sources and set questions. An annotator records which words carry which claims.
4. [Run the analysis](<https://qu-reeds.github.io/dens/pr-preview/pr-14/getting-started/#5-run-the-analysis>). Run `audit`, `timeline`, `why`, `profile` and `stress` to see what the passage makes available.

## Reproduce the proof

After [installing dens](<https://qu-reeds.github.io/dens/pr-preview/pr-14/getting-started/#install-from-the-checkout>), look for `contradicted` and `warranted` on the first lines.

```bash
dens audit cases/mibz2-post9/v053
dens audit cases/mibz2-post9/v062
```

## Further reading

- [Construction](<https://qu-reeds.github.io/dens/pr-preview/pr-14/construct/index.md>) works from evidence towards a draft, then tests it with an independent reading.
- [Cases](<https://qu-reeds.github.io/dens/pr-preview/pr-14/cases/index.md>) contains the discourse trees, grounded graphs and maps from the pilot.
- [The model](<https://qu-reeds.github.io/dens/pr-preview/pr-14/model/index.md>) defines what a reader could infer at each point in the text.
- [The research record](<https://qu-reeds.github.io/dens/pr-preview/pr-14/research/index.md>) gathers the methods, findings and limits of the evidence.
