# mibz2 · Post 14 in three drafts

Three drafts explain why ten times fewer hops needn’t mean ten times the speed. They share one grounded graph. Post 14 was the held-out text.

[How to read these annotations](<https://qu-reeds.github.io/dens/pr-preview/pr-14/cases/#inspect-the-annotations>)

## First draft, message 096

- **joint-other r4 · e1–e5**

  **1 signal, 2 alternatives for r4**

  - Signal: graphical, layout at e3: mibz2 chooses per block.
  - Alternative: **causal-cause** — the cost of building could be meant as the reason for choosing, but nothing in the wording says so
  - Also accepted: **context-background**

  - **part 1 of 2 adversative-contrast r1 · e1–e2**

    **1 signal, 1 alternative for r1**

    - Signal: dm at e2: vs
    - Alternative: **joint-list** — 'vs' could just set two figures side by side

    - part 1 of 2 e1 On Wikidata, building shortcuts took 29% of CPU cycles
    - part 2 of 2 e2 <mark>vs</mark> 26% to follow them and write the words (v0.5.33, 1 thread)
  - **part 2 of 2 elaboration-additional r3 · e3–e5**

    **1 signal, 1 alternative for r3**

    - Signal: semantic, lexical chain at e4: runs
    - Alternative: **explanation-evidence** — the prose case could be given to show that the choice is made per block

    - nucleus e3 <mark>mibz2 chooses per block.</mark>
    - **satellite causal-cause r2 · e4–e5**

      **2 signals, 1 alternative for r2**

      - Signal: dm at e4: so
      - Signal: reference, personal reference at e5: it’s
      - Alternative: **causal-result** — 'so short (that) it's cheaper' could make the short runs the main clause and the cost its result

      - satellite e4 In prose the <mark>runs</mark> are often <mark>so</mark> short
      - nucleus e5 <mark>it’s</mark> cheaper to interleave 32 walks over the full table

Records: [adjudicated](<https://github.com/qu-reeds/dens/blob/345c746a9a28c7b275df925f02b98b7844ac47a2/cases/mibz2-time/first/D.json>), [annotator a](<https://github.com/qu-reeds/dens/blob/345c746a9a28c7b275df925f02b98b7844ac47a2/cases/mibz2-time/first/D.a.json>), [annotator b](<https://github.com/qu-reeds/dens/blob/345c746a9a28c7b275df925f02b98b7844ac47a2/cases/mibz2-time/first/D.b.json>)

## Rejected draft, message 098

- **joint-other r4 · e1–e6**

  **1 signal, 2 alternatives for r4**

  - Signal: graphical, layout at e4: In 6 Wikidata blocks
  - Alternative: **joint-list** — the three paragraphs could be a list of findings
  - Also accepted: **adversative-contrast**

  - **part 1 of 3 explanation-evidence r2 · e1–e3**

    **1 signal, 1 alternative for r2**

    - Signal: semantic, lexical chain at e2: Building shortcuts
    - Alternative: **causal-cause** — the cycles spent could be what makes it less than 10x faster; no connective decides

    - nucleus e1 10× fewer hops ≠ 10× faster.
    - **satellite adversative-contrast r1 · e2–e3**

      **1 signal, 1 alternative for r1**

      - Signal: dm at e3: vs
      - Alternative: **joint-list** — 'vs' could just set two figures side by side

      - part 1 of 2 e2 <mark>Building shortcuts</mark> took 29% of CPU cycles
      - part 2 of 2 e3 <mark>vs</mark> 26% to use them
  - **part 2 of 3 adversative-contrast r3 · e4–e5**

    **1 signal, 2 alternatives for r3**

    - Signal: dm at e5: but
    - Alternative: **adversative-concession** — 5% could be granted and 62% be the point
    - Also accepted: **adversative-concession**

    - part 1 of 2 e4 <mark>In 6 Wikidata blocks</mark>, statement IDs made up 5% of the text
    - part 2 of 2 e5 <mark>but</mark> 62% of 1-row runs
  - part 3 of 3 e6 For prose we often interleave 32 walks <mark>instead</mark>

Secondary edges, outside the tree

- **adversative-contrast** s1 from [e6](<#mibz2-time-rejected-e6>) to [e2–e3](<#mibz2-time-rejected-r1>)

  **1 signal, 1 alternative for s1**

  - Signal: orphan at e6: instead
  - Alternative: **adversative-antithesis** — shortcuts could be set aside in favour of the 32 walks

Records: [adjudicated](<https://github.com/qu-reeds/dens/blob/345c746a9a28c7b275df925f02b98b7844ac47a2/cases/mibz2-time/rejected/D.json>), [annotator a](<https://github.com/qu-reeds/dens/blob/345c746a9a28c7b275df925f02b98b7844ac47a2/cases/mibz2-time/rejected/D.a.json>), [annotator b](<https://github.com/qu-reeds/dens/blob/345c746a9a28c7b275df925f02b98b7844ac47a2/cases/mibz2-time/rejected/D.b.json>)

## Published draft, message 107

- **joint-other r5 · e1–e6**

  **1 signal, 1 alternative for r5**

  - Signal: graphical, layout at e4: In 6 Wikidata blocks
  - Also accepted: **topic-solutionhood**

  - **part 1 of 2 explanation-evidence r2 · e1–e3**

    **1 signal, 1 alternative for r2**

    - Signal: reference, personal reference at e2: their
    - Alternative: **causal-cause** — the cycles spent could be what makes it less than 10x faster; no connective decides

    - nucleus e1 10x fewer hops isn’t 10x faster.
    - **satellite joint-list r1 · e2–e3**

      **1 signal for r1**

      - Signal: dm at e3: \+

      - part 1 of 2 e2 29% of CPU cycles can go on <mark>their</mark> setup
      - part 2 of 2 e3 <mark>+</mark> 26% on the walk
  - **part 2 of 2 context-background r4 · e4–e6**

    **1 signal, 1 alternative for r4**

    - Signal: semantic, lexical chain at e6: short runs
    - Alternative: **joint-other** — the two sentences share a paragraph and the words 'runs', and no connective; the IDs could also be read as the cause of the short runs that follow

    - **satellite adversative-contrast r3 · e4–e5**

      **1 signal, 2 alternatives for r3**

      - Signal: dm at e5: but
      - Alternative: **adversative-concession** — 5% could be granted and 62% be the point
      - Also accepted: **adversative-concession**

      - part 1 of 2 e4 <mark>In 6 Wikidata blocks</mark>, random IDs made up 5% of the text
      - part 2 of 2 e5 <mark>but</mark> 62% of 1-row runs.
    - nucleus e6 With <mark>short runs</mark>, as in prose, we interleave 32 walks over the full table <mark>instead</mark>.

Secondary edges, outside the tree

- **adversative-contrast** s1 from [e6](<#mibz2-time-last-e6>) to [e2–e3](<#mibz2-time-last-r1>)

  **1 signal, 1 alternative for s1**

  - Signal: orphan at e6: instead
  - Alternative: **adversative-antithesis** — the hops could be set aside in favour of the 32 walks

Records: [adjudicated](<https://github.com/qu-reeds/dens/blob/345c746a9a28c7b275df925f02b98b7844ac47a2/cases/mibz2-time/last/D.json>), [annotator a](<https://github.com/qu-reeds/dens/blob/345c746a9a28c7b275df925f02b98b7844ac47a2/cases/mibz2-time/last/D.a.json>), [annotator b](<https://github.com/qu-reeds/dens/blob/345c746a9a28c7b275df925f02b98b7844ac47a2/cases/mibz2-time/last/D.b.json>)

## Grounded graph

One graph serves all three drafts.

Boxes are claims and rounded labels are relations. Lines run from premises to conclusions. A dashed outline is weaker than conditional. 5 claims in no relation are only in the list.

**9 relations**

- `R_costs` modelled the cycles spent on building keep the gain far below ten times, however few the hops. [`p_tenth`](<#mibz2-time-p_tenth>), [`c_build`](<#mibz2-time-c_build>), [`c_use`](<#mibz2-time-c_use>) **entails** [`c_not10`](<#mibz2-time-c_not10>) Condition: assumes that a step of the full walk costs no more than a hop. Evidence: [`ev_wit`](<#mibz2-time-ev_wit>)
- `R_rest` modelled the stages that the shortcuts do not touch keep the gain far below ten times. [`p_tenth`](<#mibz2-time-p_tenth>), [`c_use`](<#mibz2-time-c_use>), [`c_rest`](<#mibz2-time-c_rest>) **entails** [`c_not10`](<#mibz2-time-c_not10>) Condition: assumes that a step of the full walk costs no more than a hop. Evidence: [`ev_wit`](<#mibz2-time-ev_wit>)
- `R_more` conditional building the shortcuts cost more than using them. [`c_build`](<#mibz2-time-c_build>), [`c_use`](<#mibz2-time-c_use>) **contrasts** [`c_more`](<#mibz2-time-c_more>) Condition: one thread, Wikidata, version 0.5.33. Evidence: [`ev_cycles`](<#mibz2-time-ev_cycles>)
- `R_hard` supported IDs make one-row runs, and rows in short runs are not skipped, so IDs are the hardest text to skip. [`p_kept`](<#mibz2-time-p_kept>), [`c_ids`](<#mibz2-time-c_ids>) **entails** [`c_hard`](<#mibz2-time-c_hard>) Evidence: [`ev_ids`](<#mibz2-time-ev_ids>)
- `R_slow` supported in prose too many rows must still be visited, so the shortcuts save too little to pay for building them. [`p_kept`](<#mibz2-time-p_kept>), [`c_prose`](<#mibz2-time-c_prose>) **causes** [`c_slow`](<#mibz2-time-c_slow>) Evidence: [`ev_cross`](<#mibz2-time-ev_cross>), [`ev_open`](<#mibz2-time-ev_open>)
- `R_choice` supported mibz2 walks the full table for prose because that is faster there. [`c_slow`](<#mibz2-time-c_slow>) **motivates** [`c_full`](<#mibz2-time-c_full>) Evidence: [`ev_open`](<#mibz2-time-ev_open>), [`ev_cross`](<#mibz2-time-ev_cross>)
- `R_rule` conditional short runs in prose are what sends it to the full table. [`c_prose`](<#mibz2-time-c_prose>) **causes** [`c_full`](<#mibz2-time-c_full>) Condition: what counts is how many of a block's rows sit in short runs (over 27 in 100), once there are 10 to 21 runs for every 100 rows; some prose blocks stay under the limit. Evidence: [`ev_rule`](<#mibz2-time-ev_rule>), [`ev_census`](<#mibz2-time-ev_census>)
- `R_block` supported mibz2 checks each block first because the shortcuts pay on some blocks and not on others. [`c_slow`](<#mibz2-time-c_slow>) **motivates** [`c_block`](<#mibz2-time-c_block>) Evidence: [`ev_open`](<#mibz2-time-ev_open>)
- `X_ids` contradicted random IDs make short runs, so those runs go to the 32 walks. [`c_ids`](<#mibz2-time-c_ids>) **causes** [`w_ids32`](<#mibz2-time-w_ids32>) Evidence: [`ev_census`](<#mibz2-time-ev_census>)

**19 claims**

- `p_tenth` verified fact on the Wikidata block shown in post 13, the shorter walk has a tenth as many hops as the full walk has steps. Evidence: [`ev_census`](<#mibz2-time-ev_census>), [`ev_post13`](<#mibz2-time-ev_post13>)
- `p_kept` verified fact the shorter walk still visits every row that sits in a short run. Evidence: [`ev_rule`](<#mibz2-time-ev_rule>)
- `c_not10` supported observation decoding Wikidata did not become ten times faster when the shortcuts came in. Evidence: [`ev_gain`](<#mibz2-time-ev_gain>), [`ev_cross`](<#mibz2-time-ev_cross>)
- `c_build` supported observation in one test on Wikidata (one thread, version 0.5.33), building the shortcuts took 29% of the CPU cycles. Evidence: [`ev_cycles`](<#mibz2-time-ev_cycles>), [`ev_wit`](<#mibz2-time-ev_wit>)
- `c_use` supported observation in the same test, using the shortcuts (following the links and writing the words) took 26%. Evidence: [`ev_cycles`](<#mibz2-time-ev_cycles>), [`ev_wit`](<#mibz2-time-ev_wit>)
- `c_more` conditional derived building the shortcuts costs more cycles than using them. Condition: true on one thread; with ten threads filling one large output, building takes 29% and using takes 41%. Evidence: [`ev_cycles`](<#mibz2-time-ev_cycles>), [`ev_wit`](<#mibz2-time-ev_wit>)
- `c_rest` supported observation in the same test, about 45% of the cycles went on stages that the shortcuts do not shorten. Evidence: [`ev_cycles`](<#mibz2-time-ev_cycles>), [`ev_wit`](<#mibz2-time-ev_wit>)
- `c_vary` supported observation these shares change with the number of threads and with how the output is stored. Evidence: [`ev_cycles`](<#mibz2-time-ev_cycles>), [`ev_wit`](<#mibz2-time-ev_wit>)
- `c_ids` supported observation in six Wikidata blocks, the share of one-row runs held by statement IDs was about 13 times their share of the text (62% against 5%). Evidence: [`ev_ids`](<#mibz2-time-ev_ids>), [`ev_wit`](<#mibz2-time-ev_wit>)
- `c_hard` supported derived most letters of a statement ID are still visited one at a time. Evidence: [`ev_ids`](<#mibz2-time-ev_ids>)
- `c_block` verified fact mibz2 chooses one method for a whole block. Evidence: [`ev_rule`](<#mibz2-time-ev_rule>)
- `c_prose` supported observation in most prose blocks, more than 40 rows in 100 sit in short runs. Evidence: [`ev_cross`](<#mibz2-time-ev_cross>), [`ev_census`](<#mibz2-time-ev_census>)
- `c_slow` supported observation on most prose blocks, the shortcuts are slower than a walk over the full table. Evidence: [`ev_cross`](<#mibz2-time-ev_cross>), [`ev_open`](<#mibz2-time-ev_open>)
- `c_full` supported fact for most prose blocks, mibz2 walks the full table instead of building shortcuts. Evidence: [`ev_rule`](<#mibz2-time-ev_rule>), [`ev_census`](<#mibz2-time-ev_census>), [`ev_open`](<#mibz2-time-ev_open>)
- `c_32` verified fact the walk over the full table is done as 32 walks at a time. Evidence: [`ev_32`](<#mibz2-time-ev_32>)
- `w_walk` contradicted observation following the links took 26% of the cycles by itself. Evidence: [`ev_cycles`](<#mibz2-time-ev_cycles>), [`ev_wit`](<#mibz2-time-ev_wit>)
- `w_allids` contradicted fact the 5% and 62% count every kind of random ID in the text. Evidence: [`ev_ids`](<#mibz2-time-ev_ids>)
- `w_ids32` contradicted fact the short runs that random IDs make in Wikidata are handled by the 32 walks over the full table. Evidence: [`ev_census`](<#mibz2-time-ev_census>), [`ev_rule`](<#mibz2-time-ev_rule>)
- `w_32` contradicted fact for prose, mibz2 still uses the shortcuts, but with 32 walks at a time. Evidence: [`ev_32`](<#mibz2-time-ev_32>), [`ev_rule`](<#mibz2-time-ev_rule>)

**2 rival explanations**

- `v_rest` the stages that the shortcuts do not touch limit the gain more than building does. Still live.
- `v_long` IDs are costly because they take up much of the text. Excluded by [`c_ids`](<#mibz2-time-c_ids>).

**10 sources of evidence**

- `ev_cycles` run: lmmx/mibz2@8c7a3476f5:research/cost-map/results/i9-stage-counters.json (lines 1146 to 1347, `1t`, `cycle_share_pct`: pass1 10.6, induction 15.0, wiring 3.7; chase\_or\_walk 12.6, spelling 13.3; `10t_direct` from line 18, `10t_stream` from line 699). Supports: 29.2% for building, 12.6% for following links, 13.3% for writing words, 44.8% for the rest; at ten threads building is 29.2% or 34.8%. Limits: one machine (i9-10900K), one file, version 0.5.33.
- `ev_gain` document: lmmx/mibz2@8c7a3476f5:docs/site/blog/2026-11-19-open-returns.md (line 36; ratios in research/explainer-film/fixtures/bench.json, line 184). Supports: 7 to 11% faster at 8 to 20 threads, version 0.5.7 against 0.5.6. Limits: 0.5.6 already skipped some rows by an older method, so this is not a comparison with the full walk.
- `ev_cross` document: lmmx/mibz2@8c7a3476f5:docs/journal/2026-11-27-explore/route-crossover-post-1080.md (table 3.1, lines 63 and 64; lines 83 and 84). Supports: time of the shortcuts over time of the full table: about 0.75 where 10 to 15 rows in 100 are kept, 2.5 where 40 to 50 are; two generated text blocks keep 42 in 100. Limits: one thread on a cloud Xeon; four of eleven documentation blocks keep only 20 to 35 in 100.
- `ev_ids` document: lmmx/mibz2@8c7a3476f5:docs/journal/2026-11-20-working-backwards.md (table, lines 78 to 85; lines 97 to 106; chart in docs/site/blog/2026-11-20-where-the-decoding-work-goes.md, line 58). Supports: statement IDs: means 4.8% of the text and 61.9% of one-row runs; reference hashes, another kind of random ID, add 3% and 6%. Limits: six blocks; the kinds of text are found by pattern.
- `ev_rule` code: lmmx/mibz2@8c7a3476f5:src/open.rs (LIMIT, line 2350; the limits, lines 2365 to 2368; cap(), line 2434; within\_cap(), line 2722). Supports: the choice is made once for a block, from its number of runs and the number of rows in runs of 16 or fewer.
- `ev_32` code: lmmx/mibz2@8c7a3476f5:src/bwt.rs (FLAGGED\_LANES, line 888; walk\_back\_room(), line 1099). Supports: the walk over the full table follows 32 chains at once. Limits: blocks under 65,536 rows are walked plainly.
- `ev_census` document: lmmx/mibz2@8c7a3476f5:research/cost-map/results/all-corpora-blocks.tsv (columns n, m, frac\_rows\_thin, is\_open\_1t; line 3 is the block of post 13). Supports: all 233 full Wikidata blocks take the shortcuts, and none of 8 text blocks does; 899,931 rows and 89,874 hops in the block shown. Limits: the text is generated; over all the Wikidata blocks there are 7.9 rows for each hop, not 10.
- `ev_open` document: lmmx/mibz2@8c7a3476f5:docs/site/blog/2026-11-19-open-returns.md (lines 38, 110, 116 and 162). Supports: 'Open has fixed setup costs, and on text, where runs are short, it is up to 5× slower. Each block is therefore checked first'; ordinary text 'mostly fails the check'. Limits: written for version 0.5.7; the limits have moved since.
- `ev_post13` document: lmmx/mibz2@8c7a3476f5:research/explainer-film/SOCIAL.md (line 210). Supports: what a reader of the thread was told in post 13.
- `ev_wit` run: cases/mibz2-time/witness.py (witness.json). Supports: adds up the shares, the means and the counts from the files above; ten times fewer hops gives at most 3 times the speed under the stated assumption. Limits: arithmetic on the repository's records, not a new measurement.

Records: [grounded graph](<https://github.com/qu-reeds/dens/blob/345c746a9a28c7b275df925f02b98b7844ac47a2/cases/mibz2-time/U.json>), [questions](<https://github.com/qu-reeds/dens/blob/345c746a9a28c7b275df925f02b98b7844ac47a2/cases/mibz2-time/Q.json>), [audience](<https://github.com/qu-reeds/dens/blob/345c746a9a28c7b275df925f02b98b7844ac47a2/cases/mibz2-time/audience.json>). The first also keeps the annotators’ gap and review notes

## What each draft conveys

### First draft

| Where | Act | Claims and relations | Note |
| --- | --- | --- | --- |
| [e1](<#mibz2-time-first-e1>) | states | [`c_build`](<#mibz2-time-c_build>) |  |
| [e2](<#mibz2-time-first-e2>) | states | [`c_use`](<#mibz2-time-c_use>) | it names both halves: following the links and writing the words |
| [r1](<#mibz2-time-first-r1>) | states, hedged | [`R_more`](<#mibz2-time-R_more>) | 'vs' sets one cost against the other, and the test is named |
| [e2](<#mibz2-time-first-e2>) | implies | [`c_vary`](<#mibz2-time-c_vary>) | the version and the thread count are given, so a reader can tell that the shares belong to one test |
| [e3](<#mibz2-time-first-e3>) | states | [`c_block`](<#mibz2-time-c_block>) |  |
| [e4](<#mibz2-time-first-e4>) | states | [`c_prose`](<#mibz2-time-c_prose>) | 'often so short', with no number |
| [e5](<#mibz2-time-first-e5>) | states | [`c_slow`](<#mibz2-time-c_slow>), [`c_32`](<#mibz2-time-c_32>) | 'cheaper' than building shortcuts |
| [e3](<#mibz2-time-first-e3>), [e5](<#mibz2-time-first-e5>) | implies | [`c_full`](<#mibz2-time-c_full>) | it chooses per block, and this is the cheaper way for prose |
| [r2](<#mibz2-time-first-r2>) | states | [`R_slow`](<#mibz2-time-R_slow>) | 'so short (that) it's cheaper' |
| [r3](<#mibz2-time-first-r3>) | implies | [`R_block`](<#mibz2-time-R_block>), [`R_choice`](<#mibz2-time-R_choice>) | the second sentence gives the reason for choosing, and no word says so |
| nowhere | omits | [`c_not10`](<#mibz2-time-c_not10>), [`R_costs`](<#mibz2-time-R_costs>) | it never says that ten times fewer hops is not ten times faster |
| nowhere | omits | [`c_rest`](<#mibz2-time-c_rest>), [`R_rest`](<#mibz2-time-R_rest>) | the other 45% is not mentioned |
| nowhere | omits | [`c_ids`](<#mibz2-time-c_ids>), [`R_hard`](<#mibz2-time-R_hard>) | nothing about IDs |

**2 differences between the first map and the reviewer’s**

- [`R_rule`](<#mibz2-time-R_rule>): first annotator no entry, reviewer implies
- [`c_more`](<#mibz2-time-c_more>): first annotator no entry, reviewer states

Records: [adjudicated](<https://github.com/qu-reeds/dens/blob/345c746a9a28c7b275df925f02b98b7844ac47a2/cases/mibz2-time/first/M.json>), [first annotator](<https://github.com/qu-reeds/dens/blob/345c746a9a28c7b275df925f02b98b7844ac47a2/cases/mibz2-time/first/M.a.json>), [reviewer](<https://github.com/qu-reeds/dens/blob/345c746a9a28c7b275df925f02b98b7844ac47a2/cases/mibz2-time/first/M.b.json>)

### Rejected draft

| Where | Act | Claims and relations | Note |
| --- | --- | --- | --- |
| [e1](<#mibz2-time-rejected-e1>) | states | [`c_not10`](<#mibz2-time-c_not10>) |  |
| [e2](<#mibz2-time-rejected-e2>) | states | [`c_build`](<#mibz2-time-c_build>) |  |
| [e3](<#mibz2-time-rejected-e3>) | states | [`c_use`](<#mibz2-time-c_use>) | 'to use them' |
| [r1](<#mibz2-time-rejected-r1>) | states, without a hedge | [`R_more`](<#mibz2-time-R_more>) | 'vs' sets one cost against the other, and nothing says that this is one test on one thread |
| [r2](<#mibz2-time-rejected-r2>) | implies, without a hedge | [`R_costs`](<#mibz2-time-R_costs>) | missing sentence: the building costs too much for a tenfold gain; the two sentences only stand side by side |
| [e4](<#mibz2-time-rejected-e4>), [e5](<#mibz2-time-rejected-e5>) | states | [`c_ids`](<#mibz2-time-c_ids>) | 'statement IDs' |
| [e6](<#mibz2-time-rejected-e6>) | implies | [`c_full`](<#mibz2-time-c_full>), [`c_32`](<#mibz2-time-c_32>) | if 'instead' means instead of shortcuts, what is left is the full table; the text does not name it |
| nowhere | omits | [`c_vary`](<#mibz2-time-c_vary>) | the test is not described, and nothing hints that the shares change |
| nowhere | omits | [`c_rest`](<#mibz2-time-c_rest>), [`R_rest`](<#mibz2-time-R_rest>) | the other 45% is not mentioned |
| nowhere | omits | [`R_hard`](<#mibz2-time-R_hard>), [`c_hard`](<#mibz2-time-c_hard>) | it does not say why one-row runs matter |
| nowhere | omits | [`c_prose`](<#mibz2-time-c_prose>), [`R_slow`](<#mibz2-time-R_slow>), [`c_slow`](<#mibz2-time-c_slow>) | no reason is given for prose |
| nowhere | omits | [`c_block`](<#mibz2-time-c_block>) | 'often' is all there is about how the choice is made |

**7 differences between the first map and the reviewer’s**

- [`R_choice`](<#mibz2-time-R_choice>): first annotator no entry, reviewer implies
- [`R_costs`](<#mibz2-time-R_costs>): first annotator implies, reviewer states
- [`R_hard`](<#mibz2-time-R_hard>): first annotator omits, reviewer implies
- [`c_hard`](<#mibz2-time-c_hard>): first annotator omits, reviewer implies
- [`c_more`](<#mibz2-time-c_more>): first annotator no entry, reviewer states
- [`c_slow`](<#mibz2-time-c_slow>): first annotator omits, reviewer implies
- [`p_tenth`](<#mibz2-time-p_tenth>): first annotator no entry, reviewer states

**1 change made in adjudication**

- w\_32: left out; possible, not the readier reading (test 1, wrong readings)

Records: [adjudicated](<https://github.com/qu-reeds/dens/blob/345c746a9a28c7b275df925f02b98b7844ac47a2/cases/mibz2-time/rejected/M.json>), [first annotator](<https://github.com/qu-reeds/dens/blob/345c746a9a28c7b275df925f02b98b7844ac47a2/cases/mibz2-time/rejected/M.a.json>), [reviewer](<https://github.com/qu-reeds/dens/blob/345c746a9a28c7b275df925f02b98b7844ac47a2/cases/mibz2-time/rejected/M.b.json>)

### Published draft

| Where | Act | Claims and relations | Note |
| --- | --- | --- | --- |
| [e1](<#mibz2-time-last-e1>) | states | [`c_not10`](<#mibz2-time-c_not10>) |  |
| [e2](<#mibz2-time-last-e2>) | states | [`c_build`](<#mibz2-time-c_build>) | 'can go', so not always |
| [e2](<#mibz2-time-last-e2>) | implies | [`c_vary`](<#mibz2-time-c_vary>) | 'can' says that it is not always so |
| [e3](<#mibz2-time-last-e3>) | states | [`c_use`](<#mibz2-time-c_use>) | if 'the walk' is taken to include writing the words, as in the earlier posts |
| [r2](<#mibz2-time-last-r2>) | implies, hedged | [`R_costs`](<#mibz2-time-R_costs>) | missing sentence: these costs are too large for a tenfold gain; 'their' ties the setup to the hops |
| [e4](<#mibz2-time-last-e4>), [e5](<#mibz2-time-last-e5>) | states | [`c_ids`](<#mibz2-time-c_ids>) | under the name 'random IDs' |
| [e4](<#mibz2-time-last-e4>), [e5](<#mibz2-time-last-e5>) | states | [`w_allids`](<#mibz2-time-w_allids>) contradicted | 'random IDs' names the whole kind, and only statement IDs were counted (map.md, test 2) |
| [e6](<#mibz2-time-last-e6>) | states | [`c_prose`](<#mibz2-time-c_prose>), [`c_full`](<#mibz2-time-c_full>), [`c_32`](<#mibz2-time-c_32>) |  |
| [e6](<#mibz2-time-last-e6>) | states, without a hedge | [`R_rule`](<#mibz2-time-R_rule>) | 'With short runs, ... we ... instead': no edge in D, because the reason is inside one unit; no limit is given |
| [e2](<#mibz2-time-last-e2>), [e6](<#mibz2-time-last-e6>) | implies | [`R_slow`](<#mibz2-time-R_slow>), [`R_choice`](<#mibz2-time-R_choice>) | missing sentence: with few rows to skip, the setup would not pay |
| [e5](<#mibz2-time-last-e5>), [e6](<#mibz2-time-last-e6>) | implies | [`R_hard`](<#mibz2-time-R_hard>) | missing sentence: these one-row runs are rows that the shortcuts cannot skip |
| [e5](<#mibz2-time-last-e5>), [e6](<#mibz2-time-last-e6>) | implies | [`X_ids`](<#mibz2-time-X_ids>) contradicted, [`w_ids32`](<#mibz2-time-w_ids32>) contradicted | the 1-row runs of IDs and 'With short runs' stand next to each other in one paragraph, and nothing says that the choice is made for a whole block |
| nowhere | omits | [`R_more`](<#mibz2-time-R_more>), [`c_more`](<#mibz2-time-c_more>) | '+' adds the two costs and does not compare them |
| nowhere | omits | [`c_rest`](<#mibz2-time-c_rest>), [`R_rest`](<#mibz2-time-R_rest>) | the other 45% is not mentioned |
| nowhere | omits | [`c_block`](<#mibz2-time-c_block>) | 'we interleave ... instead' does not say what the choice is made for |

**5 differences between the first map and the reviewer’s**

- [`R_costs`](<#mibz2-time-R_costs>): first annotator implies, reviewer states
- [`c_hard`](<#mibz2-time-c_hard>): first annotator no entry, reviewer implies
- [`c_slow`](<#mibz2-time-c_slow>): first annotator no entry, reviewer implies
- [`c_vary`](<#mibz2-time-c_vary>): first annotator implies, reviewer omits
- [`p_tenth`](<#mibz2-time-p_tenth>): first annotator no entry, reviewer states

**2 changes made in adjudication**

- w\_walk: left out, since a walk is made of hops, which write (test 1, wrong readings)
- w\_allids: states (test 2)

Records: [adjudicated](<https://github.com/qu-reeds/dens/blob/345c746a9a28c7b275df925f02b98b7844ac47a2/cases/mibz2-time/last/M.json>), [first annotator](<https://github.com/qu-reeds/dens/blob/345c746a9a28c7b275df925f02b98b7844ac47a2/cases/mibz2-time/last/M.a.json>), [reviewer](<https://github.com/qu-reeds/dens/blob/345c746a9a28c7b275df925f02b98b7844ac47a2/cases/mibz2-time/last/M.b.json>)
