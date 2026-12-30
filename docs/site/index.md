---
description: "Compare the connections in a passage with the evidence behind them."
hide: [navigation, toc]
---
<div class="home-hero" markdown>
<div class="home-copy" markdown>

Research instrument for discourse
{ .eyebrow }

# Does the reason *follow?*

**dens** compares the connections a passage makes with the evidence behind them. Trace what a reader can infer, find missing reasons and plan a clearer explanation.

[Analyse a text →](getting-started/index.md){ .start }
[Explore cases](cases.md){ .cases }
{ .home-actions }

</div>
<div class="plate">
<fieldset>
<legend>Compare drafts of mibz2 post 9</legend>
<div class="plate-head"><span>mibz2 · Post 9</span>
<label><input type="radio" name="draft" value="53" checked><span>v053</span></label>
<label><input type="radio" name="draft" value="62"><span>v062</span></label>
</div>
<div class="reading early">
<div class="passage">“Pack two values into 32 bits, <em>so</em> each hop writes a whole word.”</div>
<div class="trace" aria-hidden="true">
<span>Packing</span><span>Whole word</span>
<svg viewBox="0 0 400 112" preserveAspectRatio="none">
<path d="M55 55 C55 -8 345 -8 345 55" class="surface"/>
<path d="M55 55 C55 111 192 107 192 107 M208 107 C208 107 345 111 345 55" class="broken"/>
</svg>
<b>causal-result</b><i>×</i>
</div>
<div class="outcome"><strong>Contradicted</strong> Even unpacked, a hop writes the whole word. Packing saves space.</div>
</div>
<div class="reading late">
<div class="passage">“Pack two values into 32 bits, <em>so</em> more entries fit in cache.”</div>
<div class="trace" aria-hidden="true">
<span>Packing</span><span>Cache fit</span>
<svg viewBox="0 0 400 112" preserveAspectRatio="none">
<path d="M55 55 C55 -8 345 -8 345 55" class="surface"/>
<path d="M55 55 C55 124 345 124 345 55" class="whole"/>
</svg>
<b>causal-result</b><i>✓</i>
</div>
<div class="outcome"><strong>Warranted</strong> Smaller entries let the same cache hold more of them.</div>
</div>
</fieldset>
<small>Adapted from the pilot · Switch drafts to compare</small>
</div>
</div>

## From text to analysis

<div class="steps" markdown>
<div markdown>

### Cut the text

**You** mark one clause per line. `dens units` checks the source and numbers the units.

[Segment a passage ↗](getting-started/index.md#1-cut-the-passage)

</div>
<div markdown>

### Annotate discourse

`dens packet discourse` writes the eRST prompt. **An LLM or person** returns JSON. `dens check-d` checks it.

[Inspect the packet ↗](getting-started/index.md#2-get-the-discourse-graph)

</div>
<div markdown>

### Ground and map

**You** check sources and set questions. **Annotators** map the text to evidence. `dens validate` checks the files.

[Build the account ↗](getting-started/index.md#3-ground-the-account)

</div>
<div markdown>

### Trace the result

**dens** computes link verdicts, a timeline and answers with `audit`, `timeline`, `why`, `profile` and `stress`.

[Run the analysis ↗](getting-started/index.md#5-run-the-analysis)

</div>
</div>

<div class="try" markdown>
<div markdown>

## Try a case

After [installation](getting-started/index.md#install-from-the-checkout), reproduce the two verdicts above. Look for `contradicted` and `warranted` on the first lines.

</div>
<div markdown>

```bash
dens audit cases/mibz2-post9/v053
dens audit cases/mibz2-post9/v062
```

</div>
</div>

## Beyond the first passage

- [Construct a passage](construct.md) — plan from evidence, verify a tagged draft and get an independent reading.
- [Understand the model](model.md) — see how two graphs and a map determine what a reader could infer.
- [Read the research](research.md) — follow the journal, methods and pilot findings. So far, all experimental readers were language models.
