# Findings of the comparative pilot

Three settings, each with a different job. Every number here can be regenerated from the files in this repository
([how](EXTENDING.md#rerun-the-experiments)). What the results can and can't support is in the [journal](JOURNAL.md).

**In brief**

1. **A false "so" and a true one can look identical, and the instrument tells them apart.** Readers given the false one repeated it.
2. **Counting connectives doesn't find explanation.** Across 103 documentary sequences it has no relation to how much is
   explained, once length is held constant.
3. **The Wend passage isn't empty.** Its second half gives its reasons. Its first half reads out the tool's answer in the place where
   the reason belongs.
4. **Revision isn't a climb.** Of post 9's seven revisions, three lose a connection the draft before had. The published post 14 answers its
   question best and picks up two misleading readings on the way.
5. **The skate reveal is mostly sound, and more certain than its source.** It also moves the ten-year figure to the wrong water.
6. **The series rarely reaches biochemistry, and almost never evolutionary history.** That goes against the starting idea.
7. **Construction works as a loop, and needs its second reader.** The writer's own tags claimed more than the prose said.
8. **One prediction failed, and the test with readers says nothing about Wend.**

## 1. One "so", true and false: post 9 of the mibz2 thread

Louis and ChatGPT revised one post through eight versions. Ground truth is the Rust source and its Lean proofs, plus a small
program that runs the banana example both ways ([witness.py](../cases/mibz2-post9/witness.py)).

| Version | Message | Presented "so" | Answered (of 10) | Without what is only implied | What the change did |
|---|---|---|--:|--:|---|
| v050 | 050, ChatGPT | – | 2 | 1 | defines the word, describes packing, joins nothing |
| v051b | 051, pasted by Louis | warranted | 4 | 2 | says why there is a dictionary |
| **v053** | 053, Louis | **contradicted** | 2, and 2 misled | 1 | drops that reason; adds a false one |
| v054 | 054, ChatGPT | – | 3 | 1 | removes the false link, keeps both facts |
| v056 | 056, ChatGPT | – | 3 | **3** | explains the name; loses the hop |
| v058 | 058, ChatGPT | – | 3 | 2 | restores packing, without a reason |
| v060 | 060, ChatGPT | warranted | 5 | 2 | adds the true reason |
| v062, posted | 062, ChatGPT | warranted | 5 | 2 | says where the term comes from; stops explaining it |

**What was wrong with "so each hop writes a whole word".** Both halves are true. The link isn't. A hop writes a whole word
because the entry stands for every step up to the next kept row. Put the row number and the word's code in two separate
arrays and a hop writes the same bytes: we ran it, and `open.rs` has such an unpacked layout. Packing buys space, and saves a
memory read. ChatGPT made the objection in message 054, from the code.

**Revision wasn't a climb.** Three of the seven steps lost a connection the draft before had, and both annotators' maps agree on
which three:

- The shared dictionary's reason ("since lots of rows share the same one") was dropped at v053 and never returned to this post.
- v056 is the only version that says outright why it is a *first* return. The posted version credits the term to symbolic
  dynamics instead, so it answers "where is this from?" and no longer "what does it mean?"
- The posted text never says that one hop writes a whole word, which is what the words are for. The film clip's alt text
  shows it: "row 14, go to row 2, write 'a banana,'".

**Each of Louis's objections matches a question the instrument has open.** "I don't immediately understand… why it's the first" (055)
is followed by the version that answers `q_name`. "You've left it implied that the reason we want to pack it…" (059) is followed
by the one that answers `q_pack`. "You can't just drop quotes on something like that" (061), by the one that answers `q_origin`.
**This is not independent evidence**: the questions were written by someone who had read those objections.

**Not in any version**: on real Wikidata blocks about four hops in five write a single byte, by the repository's own
measurement. And packing's second benefit, one memory read for both halves, is documented there as well.

## 2. The rest of the thread

### Every claim in all 18 posts

[ledger.json](../cases/mibz2-thread/ledger.json) takes the published thread, alt text included, and traces each claim and each link to a file and line in mibz2, a measurement or a
Lean proof. We checked 14 entries and every contradicted one by hand; all but one stood, and that one was softened.

| | verified | supported | conditional | contradicted |
|---|--:|--:|--:|--:|
| 59 links | 29 | 10 | 20 | 0 |
| 69 claims | 50 | 10 | 6 | 3 |

**No link in the published thread is false.** A third of them hold only under a condition, usually one the post doesn't give. The three false claims are all in alt text, and small: a dot is
said to make "6 long hops" when three of the six write one character; "most" of those hops cover "a banana" when three of six do; and a ribbon of six is "split into 6 paths and 3
paths" when it is cut into 3 and 3.

**What the thread leaves out that carries the most weight**: each kept row is visited exactly once. That is why a smaller table means fewer hops (post 8), and why 90% of the
rows becomes 10% of the hops (post 13). Both posts rest on it, and neither says it.

### Post 14, a harder test

One session, new to the project, was given the runbook and post 14's drafting history and asked to do everything itself. A second then mapped the texts blind. The post explains why ten times
fewer hops isn't ten times faster.

| Version | Answered (of 10) | Without what is only implied | Misled |
|---|--:|--:|--:|
| first draft (096, ChatGPT) | 6 | 4 | 0 |
| compressed draft (098, ChatGPT), turned down by Louis | 5 | 3 | 0 |
| **published** (107, Louis) | 6 | 2 | **2** |

The published version is the best on what matters most: it answers the post's own question, gives the reason for prose, and hedges ("*can* go"). It also picked up two misleading readings that the
compressed draft didn't have:

- **"Random IDs made up 5% of the text but 62% of 1-row runs."** Only *statement* IDs were counted. The project's journal counts another kind of random string, reference hashes, separately. The
  compressed draft said "statement IDs".
- **"…62% of 1-row runs. With short runs, as in prose, we interleave 32 walks over the full table instead."** In one paragraph, this reads as though the ID-heavy parts of Wikidata get the 32 walks. The choice is
  made for a whole block, and all 233 full Wikidata blocks measured take the shortcuts. The first draft said "chooses per block".

The second annotator found both in the wording without having seen the first one's map. A third candidate, "26% on the walk", was dropped: the first annotator thought it hid the time spent writing, and
the second pointed out that a walk is made of hops, and hops write.

**The two maps agreed less here** (κ = .80, .39 and .53 for the three texts, .90, .68 and .75 on the strict reading) than on post 9.

## 3. The Wend passage: a result where the reason should be

The passage is the section of the taxi tutorial that finds two mistakes in a data job, as it stood on 28 December (lines 220–295).
All its outputs reproduce on wend 0.6.1, and everything it says is true. No link in it is false.

**It isn't uniformly thin.** Counting what is implied, 8 of 10 questions can be answered. Leaving that out, 3 can. The gap between
those two numbers is the finding, and it isn't spread evenly.

| | Says its reason | Leaves the reason to the reader | Never raises it |
|---|---|---|---|
| **Overwriting** (first half) | what goes wrong if two files share a path | why the answer is "sometimes"; why it is "never"; why that covers every month | what a name has to contain to be safe |
| **Early join** (second half) | why January waits for all three files; what is wrong with the loop | why March's file is on the list; what the mistake costs | that wend can't see what your code really writes |

The second half is dense by any of these measures. *"`compact` reads January's directory, each `partition` may write a file inside
any month's directory, and so any of the three may add to January"* gives two premises and what follows from them, in one
sentence.

**The first half answers with the tool's output.** It asks whether two files can write one path, prints `'sometimes'` and `'never'`,
and then says in words what `'sometimes'` and `'never'` mean. The reason is one step long: the fixed name is made from the pickup
month and nothing about the input file, and two files can share a pickup month. Both facts are nearby, one of them given as
a note on how the question was set up. Nothing joins them to the answer. A reader can follow every sentence and
come away knowing only that the tool said so.

**The software had a better explanation than the page.** `relate_runs` returns more than `'sometimes'`. It also returns an example of the collision:
the shared path, and the two different input months that lead to it. The tutorial takes `.same` and drops the rest.

This is a specific account of what may have been felt as "voided", and it can be checked and disputed. It isn't yet shown to be the
cause of the feeling (section 7).

## 4. The skate: a sound reveal, stated more firmly than its source

A white skate swims up a seamount far above where her kind lives, against a current, carrying an egg. Three minutes later we learn that the
mountain is an active volcano. Evidence comes from the
[preprint](https://doi.org/10.21203/rs.3.rs-11247248/v1) behind the sequence. It is by the scientists shown in it, with a co-author from the BBC, so it isn't an
independent check. It is where the film's own source says less than the film.

**The structure of the reveal.** Her odd climb is explained 62 seconds after it is first shown. Then nothing is explained for more than two minutes, while
a puzzle is set up: why this mountain, and why so many eggs? Between 36:35 and 36:56 one mechanism answers five of the nine questions and
accounts for two things shown a minute before.

**We expected the order to hold answers back more than chance would. It doesn't.** Of 1,000 random orders of the same units, 45% give their answers later. Wend and the clownfish
sequence are front-loaded: 99% and 98% of random orders are later. So the skate sequence is unusual here in *not* explaining as it goes. The clustering, one mechanism
settling several things at once, is the clearer mark of a reveal.

**Where it goes beyond the evidence.**

| The film | The preprint |
|---|---|
| Asks why she chose this peak, gives warmth, and closes with no reservation | Heat is "likely" part of it. It lists currents, terrain, little sediment, isolation and stable conditions as well |
| The current is something she fights | The same currents are proposed as a *benefit*: they bring oxygen and carry waste away |
| Ten years to hatch is the figure for the cold seafloor below | Ten years is modelled for the nursery's *own* ordinary water, at 2.24 °C, away from the vents |
| The volcano is why the summit is warm | The summit is about 1 °C warmer than her usual depth without any vent. The vents add about 1 °C more nearby |
| More than two million eggs | 1.84 ± 3.23 million egg *cases*, about one in twenty of them new |
| No hedge on any of it | "Could nearly halve", from an equation fitted to another species |

At the end, three rival explanations are still live, and the sequence gives no sign that there are any. The current is the most interesting,
because the evidence for a rival is on screen, presented as an obstacle.

**Stated too firmly.** The passage presents four or five causal links, and two to four of them are stated without the reservation their evidence calls for, whichever annotator's
graph and map are used. *Which* links differs between annotators, who drew the volcano passage's discourse differently (F = .61).

## 5. The clownfish: careful about corals, silent about anemones

Heat makes algae harmful, corals throw them out and starve. Then the clownfish's *anemone* "also" bleaches. The narration never says that
anemones live on the same algae, so the careful chain about corals doesn't reach the animal the story is about. That one missing fact is the smallest
addition that would answer "why does it bleach too?"

Three other things came from checking the science, mostly from abstracts:

- That heated algae turn harmful is the leading account, stated flatly. A 2023 review says direct evidence
  ["remains ambiguous"](https://doi.org/10.1007/s00338-023-02448-7).
- The best-evidenced way the fish help is left out. Their waste feeds the algae, and bleached anemones with fish
  [recovered their algae faster](https://pmc.ncbi.nlm.nih.gov/articles/PMC7596230/). The film credits cleaning and fanning. Fanning
  [does raise oxygen use](https://cob.silverchair.com/jeb/article-split/216/6/i/11882/CLOWNFISH-SUPPLEMENT-ANEMONE-OXYGEN-BY-FANNING); that it aids survival isn't shown.
- In the 2023 Red Sea heatwave [94–100% of anemonefish died](https://pmc.ncbi.nlm.nih.gov/articles/PMC12432162/). The film's survivors were lucky, as it says itself.

A third sequence, the eelpouts' wrestling match, has only the discourse layer. We found no independent literature on the behaviour, so there is nothing to
check it against, and no claims are made.

## 6. All six episodes

The [series report](../series/README.md) covers 104 sequences. Three results bear on the original idea.

- **Connectives don't show where the explanations are.** With length held constant, the rank correlation of "because"-type connectives with strength of explanation is −.03 (p = .77, 103 sequences).
  Narration puts causes in plain sequence: *this happens; that happens*. eRST rightly calls that `joint-sequence`, which claims no cause. So a measure built only on discourse relations
  undercounts exactly the writing that prompted this project. That is the main reason for the second graph.
- **Biochemistry and evolutionary history are rare.** Seven sequences reach molecules or cells, and two say how something evolved. What the series connects is behaviour with
  physical conditions and the ecosystem.
- **Even the nine strongest leave a link as a black box.** The idea that a powerful reveal discloses *many* connections doesn't fit this series well. A better guess is one
  mechanism that accounts for several things already seen.

## 7. Do readers bear out the predictions?

Twelve sessions of a small language model each read the start of the Wend tutorial and one version of its section, then the first eight posts and one version of post 9, and answered twenty
questions. The predictions were frozen first. Two graders, who couldn't see who had read what, agreed on 222 of 240 answers (κ = .81).

**Post 9: yes.**

| Predicted | Answers | Mean score (0–2) |
|---|--:|--:|
| answered, stated outright | 15 | 2.0 |
| answered, only implied | 15 | 2.0 |
| open | 54 | 1.12 |
| misled | 6 | 1.17 |

Among readers given a version, scores followed the predicted order (permutation test, p = .012). All three given `v053` said that packing is what makes a hop write a whole word. None
of the other nine did.

**Wend: no information.** Readers scored 1.83 of 2 with *no passage at all*, 1.97 with the original and 2.0 with the constructed version. A fourth version, the original padded
with 118 words of connectives and no reasons, scored 1.97. Everything is at the ceiling. The tutorial's opening already explains both mistakes, and these readers join any two facts left near each other. So the
experiment can't show that the original lacks anything, or that the construction helps. **Prediction 4 failed.** It also means a language model is a poor stand-in for the reader who
complained.

**An unplanned result.** On whether drafts that never mention the hop *imply* what it does, the first annotator said no and the reviewer said yes. Readers of those drafts scored 2.0 and 1.67 on that question, against 0.83 with no text. For these readers the reviewer was right.

## 8. Construction: one full turn of the loop

`dens plan` was run on the Wend graph, a passage was [written to it](../experiments/construct/wend-catch.dens.md) with every line tagged, and `dens verify` passed it. Then someone who couldn't see the tags mapped it.

| | Words | Answered (of 10) | Without what is only implied |
|---|--:|--:|--:|
| original | 310 | 8 | 3 |
| constructed | 416 | 10 | 8 |
| [revised once](../experiments/construct/wend-catch.v2.dens.md) | 485 | 10 | **10** |

**The check on the tags was needed.** 7 of the 41 tags in the first version turned out to be only implied, among them the reason January has to wait and what the mistake costs. The writer had tagged a
line with a reason it didn't state, and `verify` had believed it. The revision was written from that list. A third annotator then found every planned reason in words except two, neither of
which any question turns on.

**What this shows is limited.** The passage was built from the same graph and the same questions it is scored on, so a high score shows that the plan was carried out. It doesn't show that the passage is better. It is
half as long again. The last annotator's objection is the right one: it gives the answers to its own transfer questions, so "right answers would not show that anything was understood", and it never gives the general rule,
only the case. The plan had listed those questions to be left to the reader. The writer answered three of them, and `verify` said nothing. It does now.

## The predictions

| | | |
|---|---|---|
| P1 | Surface measures don't separate `v053` from the posted version; verdicts do | **Held**, under every pairing of annotators |
| P2 | Attacks: connectives, dropped links, shuffling | **Held** on all fifteen texts, partly by design |
| P3 | Readers answer what the model calls licensed; `v053` misleads | **Held on post 9.** No information from Wend |
| P4 | The constructed Wend passage does better with readers | **Failed**: the original was at the ceiling |
| P5 | One short stretch explains three or more things shown earlier in the skate sequence, and a rival survives | **Held**: three things, though the third by 15 seconds; three rivals |
