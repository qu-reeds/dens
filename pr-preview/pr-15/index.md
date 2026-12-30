Research instrument for discourse

# Does that really *follow?*

**dens** compares what a text connects with what the evidence supports. Trace inferences, spot missing reasons and plan clearer explanations.

[Analyse a text →](<https://qu-reeds.github.io/dens/pr-preview/pr-15/getting-started/index.md>) [Explore cases](<https://qu-reeds.github.io/dens/pr-preview/pr-15/cases/index.md>)

Compare drafts of mibz2 post 9

mibz2 · Post 9 v053 v062

“Pack two values into 32 bits, *so* each hop writes a whole word.”

Packing Whole word **causal-result***×*

**Contradicted** Even unpacked, a hop writes the whole word. Packing saves space.

“Pack two values into 32 bits, *so* more entries fit in cache.”

Packing Cache fit **causal-result***✓*

**Warranted** Smaller entries let the same cache hold more of them.

Adapted from the pilot · Switch drafts to compare

## From text to analysis

### Cut the text

**You** mark one clause per line. `dens units` checks the source and numbers the units.

[Segment a passage →](<https://qu-reeds.github.io/dens/pr-preview/pr-15/getting-started/#1-cut-the-passage>)

### Annotate discourse

`dens packet discourse` writes the eRST prompt. **An LLM or person** returns JSON. `dens check-d` checks it.

[Inspect the packet →](<https://qu-reeds.github.io/dens/pr-preview/pr-15/getting-started/#2-get-the-discourse-graph>)

### Ground and map

**You** check sources and set questions. **Annotators** map the text to evidence. `dens validate` checks the files.

[Build the account →](<https://qu-reeds.github.io/dens/pr-preview/pr-15/getting-started/#3-ground-the-account>)

### Trace the result

**dens** computes link verdicts, a timeline and answers with `audit`, `timeline`, `why`, `profile` and `stress`.

[Run the analysis →](<https://qu-reeds.github.io/dens/pr-preview/pr-15/getting-started/#5-run-the-analysis>)

## Try a case

After [installation](<https://qu-reeds.github.io/dens/pr-preview/pr-15/getting-started/#install-from-the-checkout>), reproduce the two verdicts above. Look for `contradicted` and `warranted` on the first lines.

```bash
dens audit cases/mibz2-post9/v053
dens audit cases/mibz2-post9/v062
```

## Beyond the first passage

- [Construct a passage](<https://qu-reeds.github.io/dens/pr-preview/pr-15/construct/index.md>) — plan from evidence, verify a tagged draft and get an independent reading.
- [Understand the model](<https://qu-reeds.github.io/dens/pr-preview/pr-15/model/index.md>) — see how two graphs and a map determine what a reader could infer.
- [Read the research](<https://qu-reeds.github.io/dens/pr-preview/pr-15/research/index.md>) — follow the journal, methods and pilot findings. So far, all experimental readers were language models.
