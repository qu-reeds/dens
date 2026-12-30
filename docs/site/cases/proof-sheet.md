---
description: "Compare two instances of “so” in the mibz2 pilot and audit the claims they connect."
hide: [navigation, toc]
---
# Two uses of “so” { #proof-sheet }

The mibz2 drafts both connect packing two values to an effect. The evidence supports one connection.

<div class="proof" markdown>

<fieldset class="proof-editions">
<legend>Versions on the proof sheet</legend>
<div class="proof-choices">
  <label><input type="radio" name="proof-version" value="both" checked> Both</label>
  <label><input type="radio" name="proof-version" value="v053"> v053</label>
  <label><input type="radio" name="proof-version" value="v062"> v062</label>
</div>

<div class="proof-line proof-v053">
  <a class="proof-version" href="mibz2-post9.md#v053" aria-label="Read version v053">v053</a>
  <blockquote><p>mibz2 can pack the next retained row’s index and a dictionary code for the word into one 32-bit integer, <span class="proof-word proof-query">so<sup aria-hidden="true">1</sup></span> each hop writes a whole word</p></blockquote>
  <div class="proof-note">
    <p class="proof-verdict"><span class="note-number" aria-hidden="true">1</span> Contradicted</p>
    <p>A hop writes a whole word because its entry stands for the whole walk. Separate the two values and it still does.</p>
  </div>
</div>

<div class="proof-line proof-v062">
  <a class="proof-version" href="mibz2-post9.md#v062-published-wording" aria-label="Read version v062">v062</a>
  <blockquote><p>mibz2 can pack its dictionary code and the next row’s index into 32 bits <span class="proof-word proof-stet">so<sup aria-hidden="true">2</sup></span> more entries fit in cache</p></blockquote>
  <div class="proof-note">
    <p class="proof-verdict"><span class="note-number" aria-hidden="true">2</span> Warranted</p>
    <p>Packing makes each entry smaller. The same cache can hold more of them.</p>
  </div>
</div>
</fieldset>

<div class="proof-caption" markdown>

Both drafts present a causal result. See the claims and evidence in the [grounded graph](mibz2-post9.md#grounded-graph).

</div>

</div>

## Reproduce the proof { #try-a-case }

After [installing dens](../getting-started/index.md#install-from-the-checkout), look for `contradicted` and `warranted` on the first lines.

```bash
dens audit cases/mibz2-post9/v053
dens audit cases/mibz2-post9/v062
```
