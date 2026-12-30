# Read the cases

The [public case folders](<https://github.com/qu-reeds/dens/tree/8a660c54a641e2cd0b37d1b51a95ee7e481f4aeb/cases>) let you start with the analysis. Run these commands from an [installed checkout](<https://qu-reeds.github.io/dens/pr-preview/pr-14/getting-started/#install-from-the-checkout>).

```bash
dens validate cases
dens profile cases
```

Validation lists 18 folders. Fifteen have both graphs and a map. Two constructed passages have maps without discourse graphs, and one documentary case has only discourse. Profiles require U and M, so the last one drops out. Use `dens profile cases --json` to inspect every measure.

## Inspect the annotations

Each page draws the pilot’s own JSON records.

| Text | Discourse trees | Grounded graph |
| --- | --- | --- |
| [Wend tutorial](<https://qu-reeds.github.io/dens/pr-preview/pr-14/cases/wend-catch/index.md>) | one, 47 units | yes |
| [mibz2 post 9](<https://qu-reeds.github.io/dens/pr-preview/pr-14/cases/mibz2-post9/index.md>) | nine versions | shared |
| [mibz2 post 14](<https://qu-reeds.github.io/dens/pr-preview/pr-14/cases/mibz2-time/index.md>) | three drafts | shared |
| [Blue Planet III](<https://qu-reeds.github.io/dens/pr-preview/pr-14/cases/blue-planet-iii/index.md>) | three sequences, words withheld | clownfish and skate |

**The discourse tree** records how the text presents its parts, whether or not what it says is so. Each branch names an eRST relation and the units it spans. In a nucleus and satellite pair, the satellite supports the nucleus. The parts of a multinuclear relation have equal weight. Open the line under a relation to see the signals that mark it and the alternatives: readings an annotator weighed, or the label the other annotator gave before adjudication. Highlighted words are signals.

**The grounded graph** records what is so, from sources outside the text. Its relations run from premises to a conclusion and each carries a status, from verified to contradicted. The table after it says where the text makes each item available.

The annotators were sessions of one language model, working separately. Where two of them annotated a text, the tree shown is adjudicated and the page links to both first submissions. [Agreement and its limits](<https://github.com/qu-reeds/dens/blob/8a660c54a641e2cd0b37d1b51a95ee7e481f4aeb/docs/METHODOLOGY.md>) are in the methods.

## mibz2 · One word, two verdicts

[Compare the marked sentences on the proof sheet.](<https://qu-reeds.github.io/dens/pr-preview/pr-14/cases/proof-sheet/index.md>)

```bash
dens audit cases/mibz2-post9/v053
dens audit cases/mibz2-post9/v062
```

Read the first row of each audit. Both drafts pack a dictionary code and a row index into 32 bits. What follows “so” changes.

| Draft | Claimed effect | Audit |
| --- | --- | --- |
| [v053](<https://github.com/qu-reeds/dens/tree/8a660c54a641e2cd0b37d1b51a95ee7e481f4aeb/cases/mibz2-post9/v053>) | Each hop writes a whole word | r3 · contradicted · X\_enable |
| [v062](<https://github.com/qu-reeds/dens/tree/8a660c54a641e2cd0b37d1b51a95ee7e481f4aeb/cases/mibz2-post9/v062>) | More entries fit in cache | r4 · warranted · R\_fit |

Both halves of the first claim are true. The [witness](<https://github.com/qu-reeds/dens/blob/8a660c54a641e2cd0b37d1b51a95ee7e481f4aeb/cases/mibz2-post9/witness.py>) produces the same bytes unpacked. A hop writes a whole word because each entry represents a whole journey between retained rows. Packing saves space.

[Post 9](<https://github.com/qu-reeds/dens/tree/8a660c54a641e2cd0b37d1b51a95ee7e481f4aeb/cases/mibz2-post9>) has eight text versions plus a version with film. Three of seven revisions lost a connection. [Post 14](<https://github.com/qu-reeds/dens/tree/8a660c54a641e2cd0b37d1b51a95ee7e481f4aeb/cases/mibz2-time>) compares three drafts about why ten times fewer hops needn’t mean ten times the speed. The published draft introduces two misleading readings. A separate [ledger](<https://github.com/qu-reeds/dens/blob/8a660c54a641e2cd0b37d1b51a95ee7e481f4aeb/cases/mibz2-thread/ledger.json>) traces 69 claims and 59 links across all 18 published posts.

## Wend · A missing reason

```bash
dens timeline cases/wend-catch
dens timeline cases/wend-catch --strict
dens why cases/wend-catch q_pickup
```

The [taxi tutorial](<https://github.com/qu-reeds/dens/tree/8a660c54a641e2cd0b37d1b51a95ee7e481f4aeb/cases/wend-catch>) gives the tool’s verdict about overwriting. To recover why two files can collide, join two facts. The name depends only on pickup month and two files can share that month. Later the tutorial gives the reason for delaying a join explicitly. Across the section, crediting implications licenses eight of ten answers. Requiring statements or exhibits leaves three. Compare [two constructed versions](<https://qu-reeds.github.io/dens/pr-preview/pr-14/construct/index.md>).

## Blue Planet III · Delayed explanations

```bash
dens timeline cases/bp3-e05-skate
dens why cases/bp3-e01-clownfish
dens sequences series/blue-planet-iii/s01e05.a.json --summary
```

The skate sequence eventually supplies one mechanism for several observations. Three rivals remain live. The clownfish sequence leaves a missing premise between coral and anemone bleaching. The eelpout sequence has no independent grounding, so only D is available. The [series inventory](<https://github.com/qu-reeds/dens/blob/8a660c54a641e2cd0b37d1b51a95ee7e481f4aeb/series/README.md>) uses a lighter protocol across 104 sequences in six episodes.

### Keep the words private

The public records retain IDs, timing, lengths, hashes and structure. Documentary narration and text-bearing annotations stay in the private corpus. The commands above work without it. A discourse packet needs the words and cannot be regenerated from a redacted case alone.

For authorised work, annotate inside the private checkout. Keep prompts, responses and exports there too. Follow the [publication procedure](<https://github.com/qu-reeds/dens/blob/8a660c54a641e2cd0b37d1b51a95ee7e481f4aeb/docs/EXTENDING.md#subtitles-and-protected-text>). Use `dens publish` into a fresh directory, inspect the redaction and run `dens leakcheck` against the protected sources before sharing. Never point the site build at the corpus.
