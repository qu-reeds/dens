---
description: "Compare the connections in a passage with the evidence behind them."
hide: [navigation, toc]
---
<div class="editorial-home" markdown>
<div class="opening" markdown>
<div class="opening-text" markdown>

# Inferential density { #does-that-really-follow }

How much can a reader work out from a passage? That depends on the premises it gives and how it connects them. A single “so” can carry a conclusion or give two true statements a false connection.

dens checks those connections against evidence. [Analyse a passage](getting-started/index.md).

</div>
<aside class="reading-margin" markdown>

[Blog](blog/index.md)

Essays on explanation

[Research journal](research.md#journal-and-proposals)

Dated notes and results

</aside>
</div>

<section class="proof" aria-labelledby="proof-sheet" markdown>

## Two uses of “so” { #proof-sheet }

Proof sheet · mibz2 post 9
{ .running-label }

<fieldset class="proof-editions">
<legend>Versions on the proof sheet</legend>
<div class="proof-choices">
  <label><input type="radio" name="proof-version" value="both" checked> Both</label>
  <label><input type="radio" name="proof-version" value="v053"> v053</label>
  <label><input type="radio" name="proof-version" value="v062"> v062</label>
</div>

<div class="proof-line proof-v053">
  <a class="proof-version" href="cases/mibz2-post9.md#v053" aria-label="Read version v053">v053</a>
  <blockquote><p>mibz2 can pack the next retained row’s index and a dictionary code for the word into one 32-bit integer, <span class="proof-word proof-query">so<sup aria-hidden="true">1</sup></span> each hop writes a whole word</p></blockquote>
  <div class="proof-note">
    <p class="proof-verdict"><span class="note-number" aria-hidden="true">1</span> Contradicted</p>
    <p>A hop writes a whole word because its entry stands for the whole walk. Separate the two values and it still does.</p>
  </div>
</div>

<div class="proof-line proof-v062">
  <a class="proof-version" href="cases/mibz2-post9.md#v062-published-wording" aria-label="Read version v062">v062</a>
  <blockquote><p>mibz2 can pack its dictionary code and the next row’s index into 32 bits <span class="proof-word proof-stet">so<sup aria-hidden="true">2</sup></span> more entries fit in cache</p></blockquote>
  <div class="proof-note">
    <p class="proof-verdict"><span class="note-number" aria-hidden="true">2</span> Warranted</p>
    <p>Packing makes each entry smaller. The same cache can hold more of them.</p>
  </div>
</div>
</fieldset>

<div class="proof-caption" markdown>

Both versions mark “so” as a causal result. See the claims and evidence in the [grounded graph](cases/mibz2-post9.md#grounded-graph).

</div>
</section>

<section class="reading-section" markdown>
<div markdown>

## Work through a sentence { #from-text-to-analysis }

The [getting-started guide](getting-started/index.md) takes a two-clause example from an unmarked sentence to an audited explanation.

</div>
<ol class="reading-steps" markdown>
<li markdown>

[Segment the text](getting-started/index.md#1-cut-the-passage). You mark the units. `dens units` checks them against the source.

</li>
<li markdown>

[Annotate the discourse](getting-started/index.md#2-get-the-discourse-graph). `dens packet discourse` writes an eRST prompt. You or an LLM fill it in, and `dens check-d` checks the structure.

</li>
<li markdown>

[Ground the account](getting-started/index.md#3-ground-the-account) and [map the wording](getting-started/index.md#4-map-wording-to-evidence). You check sources and set questions. An annotator records which words carry which claims.

</li>
<li markdown>

[Run the analysis](getting-started/index.md#5-run-the-analysis). Run `audit`, `timeline`, `why`, `profile` and `stress` to see what the passage makes available.

</li>
</ol>
</section>

<section class="reading-section" markdown>
<div markdown>

## Reproduce the proof { #try-a-case }

After [installing dens](getting-started/index.md#install-from-the-checkout), look for `contradicted` and `warranted` on the first lines.

</div>
<div markdown>

```bash
dens audit cases/mibz2-post9/v053
dens audit cases/mibz2-post9/v062
```

</div>
</section>

## Further reading { #beyond-the-first-passage }

- [Construction](construct.md) works from evidence towards a draft, then tests it with an independent reading.
- [Cases](cases.md) contains the discourse trees, grounded graphs and maps from the pilot.
- [The model](model.md) defines what a reader could infer at each point in the text.
- [The research record](research.md) gathers the methods, findings and limits of the evidence.

</div>
