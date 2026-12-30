---
name: dens
description: >-
  Use when planning, drafting, revising, shortening or auditing explanatory
  prose, documentation, threads or timed transcripts with the installed dens
  instrument. Takes an intended line of argument (A leads to B, B makes C
  intelligible) and its sources, keeps the annotations in files that later
  drafts reuse, checks each edit without a model call, and compares versions
  deterministically.
---

# Write with dens

dens keeps three things apart:

| | File | Who makes it |
|---|---|---|
| what the text **presents** | `D.json`: clauses, relations, signals | an annotator, from the text alone |
| what **is so** | `U.json`: claims, relations, rivals, evidence | you, from sources, never from the draft |
| what a reader can **reach** | computed from U, `audience.json` and what the text discloses | dens |

`M.json` maps the text to U. While you draft, tags on the lines do that job, so an edit costs one command and no annotation.

Results are relative to the evidence recorded and the reader declared. *Licensed* means the text gives that reader what an answer
needs. It does not mean that a person will understand it.

Read [references/contracts.md](references/contracts.md) when you create or repair a file, not before.

## Commands

| Status | Commands | Notes |
|---|---|---|
| **Installed (`master`)** | `units`, `check-d`, `validate`, `bind`, `packet`, `draft`, `agree`, `agree-m`, `audit`, `timeline`, `why`, `profile`, `stress`, `rs4`, `plan`, `verify`, `plain`, `suggest`, `effects`, `focus`, `project`, `pipeline`, `sequences`, `publish`, `leakcheck` | `dens COMMAND --help` gives the arguments. `draft` needs a separate parser and only proposes. |

`effects` and `focus` check their results in Lean and need `formal/` built (`focus --no-lean` does without). `pipeline` runs the same
stages with a ledger, for an annotation campaign with several annotators. For writing, use the folder below.

## The intended line comes first

Take the author's outline as a trajectory, A → B → C → D. The points are not topics to summarise. For each arrow write one line: what
the reader has after A that makes B follow, matter or become askable. An arrow you can only call "next" or "also" is a list. Say so,
and look for the link in the sources. Never invent one, and never reorder the author's points to suit the graph.

Record what is held back on purpose: a puzzle shown before its reason, a callback, a step left to the reader. Do not optimise for
answering everything at once, for more connectives, or for any total.

## 1. Set up once

```text
<piece>/
  README.md        the trajectory, one line to an arrow, with the relation and question that carry it
  U.json  Q.json  audience.json      shared by every version
  objectives.json  what must survive revision
  brief/case.json  {"id": "brief", "units": []}
  draft.dens.md    the tagged draft
  v1/  v2/         full readings of a finished draft: edus.txt, case.json, D.json, M.json
```

Keep it in version control. (In the dens repository, `work/` is ignored by Git, so use `cases/`.) Protected sources, and anything that quotes them, stay in
the private corpus.

1. **`audience.json`:** one reader, and the claims they arrive with.
2. **`U.json`:** only what the arrows need. One proposition to a claim, every joint premise on a relation, a status and evidence for each,
   a rival for each explanation, and the wrong links a draft might fall into. If an existing U covers the subject, copy and extend it.
3. **`Q.json`:** a question for each arrow with that arrow's relation as its goal, then a limit and a transfer question. Fix the
   questions before you see results.
4. **`objectives.json`:** the trajectory as checks, in the form that `dens project update` reads.

```json
[{"op": "upsert_objective", "objective": {"id": "a_to_b", "kind": "preserve_capability", "targets": {"questions": ["q_b"]}}},
 {"op": "upsert_objective", "objective": {"id": "late_reason", "kind": "delayed_reveal", "targets": {"claims": ["c_odd"]}}},
 {"op": "upsert_objective", "objective": {"id": "no_false_link", "kind": "avoid_misleading", "targets": {"forbid": ["X_wrong"]}}}]
```

```bash
mkdir -p work
dens validate <piece>
dens suggest <piece>/brief --brief                              # connections U offers, found without reading Q
dens plan <piece>/brief                                         # premises before what uses them
dens plan <piece>/brief --policy reveal --explain <claim>       # the observation first, its reason later
```

Read a plan as what each point needs before it. Where it disagrees with the trajectory, the trajectory stands: supply the premise in a
clause, or record the delay as intended.

## 2. Draft, and check every edit

One clause to a line in `draft.dens.md`, opening with the U ids that its words give the reader, or `{}`. An exhibit's tag goes on its
fence.

```text
{p_mix} Two files can hold trips from the same month,
{R_same c_same} so both can be given one path.
```

```bash
dens verify <piece>/brief <piece>/draft.dens.md --planned > work/now.json
```

It reports a missing element, a premise used before it is given, a connective with no relation behind it, a missing hedge, and which
questions are answered and where. Fix the errors. Read each warning and decide: a delay you recorded is not a fault.

**The tags are the annotation, and they stay on their lines.** Move, cut or insert lines and the rest keeps its tags. Re-tag only the lines whose
words changed. To see what an edit did, keep the last result and compare:

```bash
cp <piece>/draft.dens.md work/before.dens.md                    # before editing
diff <(dens verify <piece>/brief work/before.dens.md) <(dens verify <piece>/brief <piece>/draft.dens.md)
```

This is where nearly all revision happens, and it needs no model call. dens trusts the tags, so tag only what the words say. A
generous tag hides the gap you are looking for.

When shortening, cut detail and examples before a line that carries an arrow. If a setup goes, so does its callback. A hedge keeps the
strength that U gives the claim.

## 3. Read the finished text once

The tags say what you meant. `D` and `M` record what the words present, so make them when the prose is settled, not for each edit.

```bash
dens plain <piece>/draft.dens.md > work/v1.txt                  # polish this, then cut the result into clauses
dens units --edus <piece>/v1/edus.txt --case <piece>/v1
# give v1/case.json a "title" and a "situation": what the text is and who reads it. The packets show the situation.
dens packet discourse <piece>/v1 > work/D.md                    # the answer is v1/D.json
dens check-d <piece>/v1 <piece>/v1/D.json
dens packet map <piece>/v1 > work/M.md                          # the answer is v1/M.json
dens bind <piece>/v1                                            # records which D the map was written against
dens validate <piece>
```

Give each packet to a fresh session that has not seen the tags, the plan or `README.md`. One reading is enough for writing. Say in
`annotator` who made it, and whether they also wrote U. A second annotator and `dens agree` are for research claims about the text.

```bash
dens audit <piece>/v1                  # links the text presents that nothing supports, or that it overstates
dens why <piece>/v1                    # what each answer rests on, and the smallest addition for an open one
dens timeline <piece>/v1 --strict      # when each thing becomes available, with nothing implied counted
```

## 4. Compare versions

```bash
dens project migrate <piece> --out work/piece.json              # every version, one file
dens project update work/piece.json --ops <piece>/objectives.json
dens project compare work/piece.json v1 v2                      # --json for the receipt
dens project sequence work/piece.json                           # all versions in a table
```

The project file is built from the folder. Rebuild it whenever the folder changes, and apply `objectives.json` again, because `migrate`
starts without objectives. A version is called by its folder name when there are two or more, `brief` included. `compare` names what was gained, lost, newly misleading
or regressed, delays and forbidden links included. Go down the arrows, not the totals: a version with fewer strict answers can be the better text.

To compare two orders of the same clauses, add a schedule that lists every unit, then run `dens project compare FILE v1 v1 --schedule-b alt`:

```json
[{"op": "set_disclosure_schedule", "rendering_id": "v1", "name": "alt", "order": ["e3", "e1", "e2"]}]
```

## What an edit costs

| What changed | Redo | Keep |
|---|---|---|
| words in the draft | the tags on those lines | everything else |
| a claim, status or question | that entry in `U.json` or `Q.json`, then rerun | every D and M |
| words of a clause in a version already read | copy the folder's D and M to a new version, run `units`, re-read the entries on that clause, and correct any signal that quoted the old words; then `check-d` and `dens bind <piece>/v2 --rebind` | the other entries |
| a relation in D | that relation, then `dens bind <piece>/v2 --rebind`, which names the map entries to re-read; pass their edges to `--accept` | the other entries |
| a clause added or removed in a version already read | shift the later clause numbers in the copied D and M with a short script, attach the new clause, then `check-d` and `--rebind`. It lists every later edge, because the numbers moved: check that each still joins the same clauses, then accept them | the judgements themselves |
| most of the text | a new version, read afresh | U, Q, audience, objectives |

`--accept` says that you checked those entries. Never pass it unchecked to clear the message. A map that no longer matches its graph is refused
by every command that uses both.

## Where to stop

- **Mechanical faults go to dens.** Alignment, references, signals, premise order and verdicts are computed. Never ask a model for them,
  and never write a verdict that dens derives.
- **A model or person decides what words mean:** tags, D, M and what the sources support. Each decision is made once and kept in its file.
- **No review loops.** Do not have one model critique a whole graph and another rewrite it. Send back one named entry. Leave a real
  disagreement as `alt` or `indeterminate`.
- **No simulated readers or graders** while drafting. Those belong to a study with a contract frozen first.

The text is ready when `verify` has no errors and every remaining warning is a choice, the one full reading shows no counterfeit or
overstated link, every arrow is stated or left to the reader on purpose, and the held-back reasons still arrive. What is left after that is
taste, and the author's.
