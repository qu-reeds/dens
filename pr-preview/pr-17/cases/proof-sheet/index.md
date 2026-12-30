# Two uses of “so”

The mibz2 drafts both connect packing two values to an effect. The evidence supports one connection.

Versions on the proof sheet

Both  v053  v062

[v053](<https://qu-reeds.github.io/dens/pr-preview/pr-17/cases/mibz2-post9/#v053>)

> mibz2 can pack the next retained row’s index and a dictionary code for the word into one 32-bit integer, so<sup aria-hidden="true">1</sup> each hop writes a whole word

1 Contradicted

A hop writes a whole word because its entry stands for the whole walk. Separate the two values and it still does.

[v062](<https://qu-reeds.github.io/dens/pr-preview/pr-17/cases/mibz2-post9/#v062-published-wording>)

> mibz2 can pack its dictionary code and the next row’s index into 32 bits so<sup aria-hidden="true">2</sup> more entries fit in cache

2 Warranted

Packing makes each entry smaller. The same cache can hold more of them.

Both drafts present a causal result. See the claims and evidence in the [grounded graph](<https://qu-reeds.github.io/dens/pr-preview/pr-17/cases/mibz2-post9/#grounded-graph>).

## Reproduce the proof

After [installing dens](<https://qu-reeds.github.io/dens/pr-preview/pr-17/getting-started/#install-from-the-checkout>), look for `contradicted` and `warranted` on the first lines.

```bash
dens audit cases/mibz2-post9/v053
dens audit cases/mibz2-post9/v062
```
