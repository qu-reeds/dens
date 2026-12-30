---
name: compose-with-dens
description: Use to plan and draft a dens blog post with dens itself, before write-blog-post. It takes the author's intended trajectory (A leads to B, B makes C intelligible), grounds it in the research, uses dens to expose and strengthen the links between its points, holds the draft to the graph, compares revisions, and hands over prose to finish in Louis's voice.
---

# Compose an essay with dens

An essay starts from what its author means to do: a trajectory such as A → B → C → D. The points are not topics to cover. The
value is in the arrows: why A leads to B, how B makes C intelligible, how D changes what A meant. **That trajectory is the
specification.** dens makes each arrow explicit, shows where one is weak, and shows whether it survived a revision.

The author decides what is worth saying. The graph decides what the evidence will bear. The agent helps to articulate the first
without exceeding the second, and dens never writes a sentence.

Every result here is relative to the evidence you recorded and the reader you declared. A question that comes out *licensed*
means the text gives that reader what the answer needs. It doesn't mean that a person will understand it.

The general skill [dens](../../../skills/dens/SKILL.md) covers the working loop: how the files fit together, what an edit costs and how versions
are compared. This one adds what an essay on this blog needs. Run commands from the repository root.

## 1. Write down the trajectory

Take it from the author's outline, notes or conversation, in their order and their words. If all you have is a subject, read the
sources and draft a trajectory from what the author has said matters about it. Put it at the top of `README.md`, one line to an
arrow:

```text
Claim: <what the essay establishes, in one sentence>
A → B  <why A raises or leads to B>
B → C  <what B supplies that makes C intelligible>
C → D  <…>
D ⇒ A  <how D changes the significance of something already read>
Held back on purpose: <what the reader is to wonder about, from where to where, and what settles it>
```

An arrow that you can only label "next" or "also" is a list, not a step. Say so in `README.md`, and look for the link in the
sources before drafting. Don't invent a link, and don't drop or reorder the author's points to suit the graph.

Then name the sources each arrow rests on: journal entries, findings, cases, papers, code. Read all of them before choosing what
to leave out.

If a case already grounds the subject, copy its `U.json` and extend the copy. Don't ground the same facts twice, and don't
edit the original case for the essay's sake. Otherwise start a new folder.

```text
cases/<essay>/
  README.md        the trajectory, the sources, the connections kept and cut with reasons, what each revision changed
  audience.json    who the reader is and what they already know
  U.json  Q.json   what is so, and what the reader should be able to answer
  objectives.json  the arrows and delays that must survive revision
  source/          the passage of the research record that makes the argument now
  v1/  v2/         each draft: draft.dens.md (tagged), then case.json, D.json and M.json from an independent reading
```

Commit these with the essay. They are the evidence behind it, negative findings included.

**If any source is in the private corpus,** work in `$DENS_CORPUS/annotations/<essay>/` instead, in the same
layout. Write glosses, notes, questions and the essay in your own words. Add `"rights": "protected: text only in the private corpus"`
to each `case.json` that `dens units` writes there. Then publish, sending the shared files through `source/` so that they are
checked against the protected passage too. Never copy them across by hand.

```bash
P=$DENS_CORPUS/annotations/<essay>; C=cases/<essay>
cp $P/{U,Q,audience,objectives}.json $P/source/
dens publish $P/source $C/source && mv $C/source/{U,Q,audience,objectives}.json $C/ && rm $P/source/{U,Q,audience,objectives}.json
dens publish $P/v2 $C/v2                         # and each other version that may be public
```

`publish` replaces a string that shares four words with that passage. If it reports any, reword the private original and publish
again. It copies only JSON, so write the public `README.md` afresh. It can't see wording from elsewhere in the corpus, which the
leak check in step 8 looks for. Protected wording never enters this repository, a tagged draft or a pull request.

## 2. Lift the source into a graph

1. **Reader.** In `audience.json`, describe one reader and list the claims they arrive with. An essay's reader usually knows
   nothing of dens, eRST or the journal, so the list is short.
2. **What is so.** Write `U.json` from the evidence by [runbook/ground.md](../../../runbook/ground.md): one proposition to a claim,
   every joint premise on a relation, a status and evidence for each, and at least one rival for each explanation. Include what
   is refuted, so that a draft can be caught saying it.
3. **The arrows.** Give each one the relation in `U.json` that warrants it, and a question in `Q.json` that has that relation as its
   goal. Note both IDs beside the arrow in `README.md`, and write it as an objective in `objectives.json`, with each delay held back on
   purpose ([the form](../../../skills/dens/SKILL.md#1-set-up-once)). An arrow about the order of telling (a contrast, a change of subject, a
   question raised) may have no relation in the world. Say which it is, so that nobody writes "because" for it.
4. **What else the reader should be able to answer.** Add a *limit* question and a *transfer* question that
   applies the idea to a case the essay won't discuss. Keep one or two back in `README.md` for step 7. Don't change the questions once you have seen results.
5. **How the record argues now.** Cut its key passage into `source/edus.txt`, one clause to a line. Then add the discourse and the map.

```bash
dens units --edus cases/<essay>/source/edus.txt --source journal/<entry>.md --case cases/<essay>/source
dens packet discourse cases/<essay>/source      # one annotator is enough here: save the answer as D.a.json, copy it to D.json
dens packet map cases/<essay>/source            # save as M.json
dens bind cases/<essay>/source                  # records which D the map was written against
dens validate cases/<essay>
```

After `dens units`, give each new `case.json` a `title` and a `situation` (what the text is and who reads it). The packets show the
situation, and the site can't draw a case without a title.

Hand each packet to a fresh session with nothing else in view. Record who did which stage.

## 3. Find where the trajectory can be strengthened

```bash
dens why cases/<essay>/source                   # what each answer rests on, and the smallest additions that would license the open ones
dens profile cases/<essay>/source               # licensed against strict: the gap is what the source only implies
dens timeline cases/<essay>/source --strict     # where each thing becomes available when nothing implied is counted
dens audit cases/<essay>/source                 # presented links with nothing behind them
dens plan cases/<essay>/source                  # the smallest set of claims and relations that answers the questions
```

Read the output against the arrows, not as a ranking of topics.

| Signal | What it suggests |
| --- | --- |
| a relation that would license an open question | the source leaves out a reason, so the essay should give it |
| licensed, but not under `strict` | the reader has to supply a step: state it if an arrow depends on it, or leave it to them on purpose |
| `explains …, first shown N units earlier` | an outcome waited for its cause: a possible reveal, or a needless delay |
| one relation in the plans of several questions (compare `--questions q1`, `--questions q2`) | a central idea: give it the worked example and the figure |
| a relation whose premises come from separate parts of the source | the essay's own contribution may be putting them side by side |
| `counterfeit` or `overstated` in the audit | don't repeat the link: correct it, or say what is missing |
| `U cannot support` in the plan | an arrow has no warrant: tell the author, and narrow the claim or show it as open |

`dens suggest CASE --brief` ranks candidate connections without reading your questions. `dens effects` shows which witnesses each point of
a passage makes available, and `dens focus` models a reader with limited memory. Both check their results in Lean, once `formal/` is built
([formal/README.md](../../../formal/README.md)). All three are optional, and none has been tested on readers.

Take up a connection when it strengthens an arrow, or when it lets a later point change how an earlier one reads. List the others in
`README.md` with the reason each was left out. A connection being true, or often used, is no reason to include it.

## 4. Settle the disclosure within the trajectory

The trajectory gives the order of the main points. The plans show what each point needs before it, and what could wait.

```bash
mkdir -p work                                   # ignored by Git
dens plan cases/<essay>/source --json > work/direct.json
dens plan cases/<essay>/source --policy reveal --explain <claim>
```

- **Direct** puts premises before what uses them. Use it when the reader has no reason yet to find the outcome odd.
- **Reveal** shows an observation, raises the question, then gives the reasons. Use it when the reader can see that the
  observation is odd before knowing why. If they need the explanation to notice the puzzle, go direct.

Where a plan and the trajectory disagree, the trajectory stands. The plan has found one of two things: a premise the reader needs
sooner, which you can supply in a clause where it is needed, or a delay the author wants, which you record as held back.

**Don't optimise for saying everything at once.** The planner and the strict counts both favour explicitness. An essay may delay an
explanation, plant a detail and call it back, or leave a step for the reader to take. Those are worth more than a licensed answer
at every line. What a delay needs is a reader who knows that a question is open, and an answer that arrives. Treat the suggested
connectives, and the `leave` moves, as options.

## 5. Draft against the graph

Write `v1/draft.dens.md`, one clause to a line, each opening with the claims and relations it gives the reader. Use `{}` for a
line that gives none. A figure's or exhibit's tag goes on its opening fence.

```text
{p_mix} Two files can hold trips from the same month,
{R_same c_same} so both can be given one path.
```

```bash
dens verify cases/<essay>/source cases/<essay>/v1/draft.dens.md --planned
dens plain cases/<essay>/v1/draft.dens.md > work/v1.txt
```

`source` only supplies the shared graph and questions here. Fix every error. Read every warning and decide: a hedge that is
missing matters, and a transfer question answered in the text may be a choice. A relation used before its premises is
reported too: check that each is a delay you recorded.

Work in this loop. The tags are the annotation and they stay on their lines, so an edit means re-tagging the lines it changed and running
`verify` again, with nothing to annotate afresh. `diff` the output from before and after to see what the edit did.

Tag a line only with what its words say. The checker trusts the tags, so a generous tag hides the gap you are looking for.

## 6. Turn it into prose

Copy [docs/blog-template.md](../../../docs/blog-template.md) and write the essay from `work/v1.txt` with
[write-blog-post](../write-blog-post/SKILL.md) and [register](../register/SKILL.md). The tagged lines are the argument, not the
text: join them, vary them and give them Louis's voice. Three things survive the rewriting, and any later cut for
length:

- **every arrow.** Cut a detail or an example before a reason that joins two points. A shorter version that keeps A, B, C and D and
  loses why each leads to the next has lost the essay.
- **every callback.** If the setup goes, so does its return, and the other way round.
- **every hedge and scope,** at the strength `U.json` gives the claim.

No claim ID, status name or dens command appears in the essay unless the essay is about it.

## 7. Compare revisions

The finished prose is a new text, so read it afresh. Cut it into `v2/edus.txt` from the rendered page (Markdown links and emphasis
would not match a `--source` check), run `dens units` without `--source`, and give the packets to a session that hasn't seen the tags,
the plan or `README.md`.

```bash
dens units --edus cases/<essay>/v2/edus.txt --case cases/<essay>/v2
# D.json and M.json from the packets, then:
dens bind cases/<essay>/v2
dens audit cases/<essay>/v2
dens project migrate cases/<essay> --out work/essay.json
dens project update work/essay.json --ops cases/<essay>/objectives.json
dens project compare work/essay.json source v2
```

For an essay kept in the private corpus, publish first and run the three `project` commands on the published copy.

For an edit after this reading, keep the entries it didn't touch
([what an edit costs](../../../skills/dens/SKILL.md#what-an-edit-costs)).

Go down the arrows in `README.md` and mark each one stated, left to the reader on purpose, or lost, using its question and relation.
Then look for a link the essay now presents that nothing supports. Compare arrow by arrow and never by totals: a version with a
lower strict count can be the better essay. Ask the same fresh reader the held-back questions, from the prose
alone.

One round is enough to publish. Revise by restructuring, record in `README.md` what changed and why, and stop when the remaining
differences are matters of taste.

## 8. Hand over

- `dens validate cases/<essay>` passes, and `README.md` says who annotated what. If one session did more than one stage, say so.
- A version with a `D.json` needs a page under `docs/site/cases/`, or the site check fails
  ([docs/SITE.md](../../../docs/SITE.md#annotation-pages)). Give the essay's case one page.
- The essay's closing record links to `cases/<essay>/` and to the journal entries.
- Report the comparison only as what it is: the plan's coverage, for a declared reader, as mapped by a named annotator. The
  questions that shaped the essay favour it.
- With the corpus checked out, `dens leakcheck . --allow corpus/leak-allow.json` is clean. Never paste its output.
- Continue with [link-and-gloss](../link-and-gloss/SKILL.md) and [publish-page](../publish-page/SKILL.md).
