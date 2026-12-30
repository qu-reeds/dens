# Read the cases

The [public case folders](<https://github.com/qu-reeds/dens/tree/2530a7e3a66af868aef5cfc710eba81638da9172/cases>) let you start with the analysis. Run these commands from an [installed checkout](<https://qu-reeds.github.io/dens/pr-preview/pr-5/getting-started/#install-from-the-checkout>).

```bash
dens validate cases
dens profile cases
```

Validation lists 18 folders. Fifteen have both graphs and a map. Two constructed passages have maps without discourse graphs, and one documentary case has only discourse. Profiles require U and M, so the last one drops out. Use `dens profile cases --json` to inspect every measure.

## mibz2 · One word, two verdicts

```bash
dens audit cases/mibz2-post9/v053
dens audit cases/mibz2-post9/v062
```

Read the first row of each audit. Both drafts pack a dictionary code and a row index into 32 bits. What follows “so” changes.

| Draft | Claimed effect | Audit |
| --- | --- | --- |
| [v053](<https://github.com/qu-reeds/dens/tree/2530a7e3a66af868aef5cfc710eba81638da9172/cases/mibz2-post9/v053>) | Each hop writes a whole word | r3 · contradicted · X\_enable |
| [v062](<https://github.com/qu-reeds/dens/tree/2530a7e3a66af868aef5cfc710eba81638da9172/cases/mibz2-post9/v062>) | More entries fit in cache | r4 · warranted · R\_fit |

Both halves of the first claim are true. The [witness](<https://github.com/qu-reeds/dens/blob/2530a7e3a66af868aef5cfc710eba81638da9172/cases/mibz2-post9/witness.py>) produces the same bytes unpacked. A hop writes a whole word because each entry represents a whole journey between retained rows. Packing saves space.

[Post 9](<https://github.com/qu-reeds/dens/tree/2530a7e3a66af868aef5cfc710eba81638da9172/cases/mibz2-post9>) has eight text versions plus a version with film. Three of seven revisions lost a connection. [Post 14](<https://github.com/qu-reeds/dens/tree/2530a7e3a66af868aef5cfc710eba81638da9172/cases/mibz2-time>) compares three drafts about why ten times fewer hops needn’t mean ten times the speed. The published draft introduces two misleading readings. A separate [ledger](<https://github.com/qu-reeds/dens/blob/2530a7e3a66af868aef5cfc710eba81638da9172/cases/mibz2-thread/ledger.json>) traces 69 claims and 59 links across all 18 published posts.

## Wend · A missing reason

```bash
dens timeline cases/wend-catch
dens timeline cases/wend-catch --strict
dens why cases/wend-catch q_pickup
```

The [taxi tutorial](<https://github.com/qu-reeds/dens/tree/2530a7e3a66af868aef5cfc710eba81638da9172/cases/wend-catch>) gives the tool’s verdict about overwriting. To recover why two files can collide, join two facts. The name depends only on pickup month and two files can share that month. Later the tutorial gives the reason for delaying a join explicitly. Across the section, crediting implications licenses eight of ten answers. Requiring statements or exhibits leaves three. Compare [two constructed versions](<https://qu-reeds.github.io/dens/pr-preview/pr-5/construct/index.md>).

## Blue Planet III · Delayed explanations

```bash
dens timeline cases/bp3-e05-skate
dens why cases/bp3-e01-clownfish
dens sequences series/blue-planet-iii/s01e05.a.json --summary
```

The skate sequence eventually supplies one mechanism for several observations. Three rivals remain live. The clownfish sequence leaves a missing premise between coral and anemone bleaching. The eelpout sequence has no independent grounding, so only D is available. The [series inventory](<https://github.com/qu-reeds/dens/blob/2530a7e3a66af868aef5cfc710eba81638da9172/series/README.md>) uses a lighter protocol across 104 sequences in six episodes.

### Keep the words private

The public records retain IDs, timing, lengths, hashes and structure. Documentary narration and text-bearing annotations stay in the private corpus. The commands above work without it. A discourse packet needs the words and cannot be regenerated from a redacted case alone.

For authorised work, annotate inside the private checkout. Keep prompts, responses and exports there too. Follow the [publication procedure](<https://github.com/qu-reeds/dens/blob/2530a7e3a66af868aef5cfc710eba81638da9172/docs/EXTENDING.md#subtitles-and-protected-text>). Use `dens publish` into a fresh directory, inspect the redaction and run `dens leakcheck` against the protected sources before sharing. Never point the site build at the corpus.
