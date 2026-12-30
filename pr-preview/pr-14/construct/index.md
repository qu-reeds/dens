# Write from a graph

Start with a grounded account, an audience and frozen questions. The planner works from these before any prose exists. Try the full loop with the Wend tutorial.

## Choose what to disclose

```bash
dens plan cases/wend-catch
dens plan cases/wend-catch --questions q_same q_never
dens plan cases/wend-catch --policy reveal --explain c_same
```

The default direct plan places prerequisites first. A reveal can show an outcome before supplying its reason. Read the proposed moves as obligations for a writer. A **leave** move reserves a question for the reader to answer independently. A connective suggestion gives you a wording option.

## Write and verify

Tag every line with the IDs it carries. Use `{}` for a line that carries nothing. For example, `{c_same R_same} so both can be given one path,` commits the writer to expressing both a claim and its reason. Inspect the [first draft](<https://github.com/qu-reeds/dens/blob/469c020ecd8e8af7f5daa0189836b1685fb2d746/experiments/construct/wend-catch.dens.md>) and [revision](<https://github.com/qu-reeds/dens/blob/469c020ecd8e8af7f5daa0189836b1685fb2d746/experiments/construct/wend-catch.v2.dens.md>).

```bash
mkdir -p work
draft=experiments/construct/wend-catch.v2.dens.md
dens verify cases/wend-catch "$draft" --planned
dens plain "$draft" > work/revision.txt
```

`--planned` recomputes the default plan. Pass the same `--questions` if you selected a subset. Check a custom reveal order separately. Verification catches missing planned relations, premature dependencies, unsupported connective use and open goals. Read the warnings even when `"ok": true`. The revision answers three questions the plan left for transfer.

## Commission a fresh reading

**The checker trusts your tags.** Hand only the stripped prose to someone who has never seen them. Segment it again, build a new discourse packet and repeat the [analysis workflow](<https://qu-reeds.github.io/dens/pr-preview/pr-14/getting-started/index.md>) against the frozen U, audience and Q. Keep each version’s D and M separate. Compare the independent map with your intended disclosures, revise and repeat.

```bash
dens profile cases/wend-catch cases/wend-catch/built cases/wend-catch/built2
```

| Version | Words | Licensed | Strict |
| --- | ---: | ---: | ---: |
| Original | 310 | 8/10 | 3/10 |
| First construction | 416 | 10/10 | 8/10 |
| Revision | 485 | 10/10 | 10/10 |

Seven of the first draft’s 41 tags were only implied on independent reading. The revision makes more reasons explicit and is longer. These are the questions used to plan it, so this demonstrates coverage of the plan. Whether people learn more remains open. See the [pilot record](<https://qu-reeds.github.io/dens/pr-preview/pr-14/research/index.md>).
