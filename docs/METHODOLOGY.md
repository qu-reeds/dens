# Methodology

The short version is in the [README](../README.md). This is the full definition of what is recorded, what is computed
from it, and what each number may be taken to mean.

## 1. The idea

An explanation can go wrong in two ways that look alike on the page. It can say "so" where nothing follows, and it can
have a real reason in hand and not say it. Judging either needs two things kept apart: what the *text presents* as
connected, and what *is* connected. eRST gives a good account of the first. It says nothing about the second, and wasn't
meant to: in eRST a false "because" is still a causal relation.

So `dens` leaves eRST as it is and puts a second graph beside it.

| Layer | Holds | Made by | Never contains |
|---|---|---|---|
| **D**, discourse | eRST: primary tree, secondary edges, signals | two annotators, from the text alone | any judgement of truth |
| **U**, what is so | claims and typed relations, each with evidence and a status; rival explanations | an annotator with the sources, before the map | eRST labels |
| **M**, map | where the text makes each element of U available, and what each presented link corresponds to | an annotator with both, then a second one | verdicts: they are computed |
| **Q**, questions | what someone who understood should be able to answer, and wrong beliefs to watch for | written from U, before the map | |
| **audience** | what the reader is taken to know already | stated for each case | |

From these, `dens` computes what a reader could work out after each unit: K(t).

## 2. D: the discourse graph

eRST with GUM's relation inventory, unaltered. `dens check-d` enforces the tree (one root, adjacent parts, no overlap, no
multinuclear label on a two-part relation) and the four published constraints on secondary edges, among them that a
secondary edge must rest on an orphaned connective or another licensed signal. `dens rs4` exports to rstWeb.

## 3. U: what is so

A directed hypergraph. A relation runs from all its premises together to one conclusion, because most real reasons are
joint: the path depends only on the pickup month, *and* two files can share a pickup month.

- **Types**: `entails`, `evidences`, `causes`, `mechanism`, `history`, `constrains`, `enables`, `motivates`,
  `counterfactual`, `contrasts`, `cooccurs`. None is an eRST label, and a test checks that.
- **Status**: `verified`, `supported`, `modelled`, `conditional`, `hypothesis`, `unsupported`, `contradicted`. The first four
  need evidence that names a source, a place in it, and its limits.
- **Following from.** A claim is available if it was given, or if a relation the reader has leads to it from premises that
  are all available. A chain is as strong as its weakest link. By default a chain counts if every link is `conditional`
  or better: what holds under a model or a stated condition gets through, and is tracked as such, and a `hypothesis` doesn't.
  `--threshold` moves the line.
- Inference runs forward only. Seeing the effect doesn't give you the cause. That needs its own `evidences` relation, whose
  premises include whatever rules out the other causes.
- **Rivals** stay live until something the text discloses excludes them.

## 4. M: how the text meets the world

Each entry says that at some units, or on some edge of D, the text `states`, `exhibits` (a table, code, output), `implies`,
`asks` or `omits` some elements of U.

`implies` is where judgement concentrates, so everything is computed twice: once counting it, once not. The two readings
bracket the answer. In the pilot the gap was large (Wend: 8 of 10 questions against 3).

### The correspondence principle

Each eRST relation that claims a dependency is given the set of U types that would make it more than rhetoric
(`inventory.PRESENTS`). `causal-cause` can be made good by a cause, a mechanism, an entailment, a constraint, a motive or a
history. It can't be made good by a co-occurrence, or by evidence. The verdict on a presented link follows:

| Verdict | The U relation it maps to is… |
|---|---|
| warranted | of a fitting type, and `supported` or better |
| conditional | of a fitting type, and `modelled`, `conditional` or `hypothesis` |
| mistyped | real, but of another type: a sign presented as a cause |
| unsupported, contradicted | that, in U |
| organisational | none: the link orders the text and commits the reader to nothing about the subject |
| indeterminate | not settled |

**Counterfeit** = mistyped + unsupported + contradicted. **Overstated** = a conditional link stated without a hedge.

A link inside a single unit, or in a layout, has no edge in D and counts all the same. Otherwise the result would depend on how
finely the text was cut. A false link that is only `implied` is reported apart (`implied_false`).

The mapping is many to many, and both failures of correspondence are informative: links with nothing behind them, and
relations in U that no edge of D marks. The second is common in narration, which puts a causal chain in plain sequence.

## 5. What is computed

**There is no single density score, on purpose.** One number would hide which of these had moved, and would invite the
padding that the measures are there to catch.

| Measure | Meaning |
|---|---|
| licensed / misled / open | questions the reader could answer from what the text and their prior knowledge give; questions where a wrong belief has been planted; the rest |
| explained | claims in the text that some disclosed, sound relation accounts for |
| retro | of those, how many were shown first and explained later, and by how long |
| rivals live | alternatives nothing disclosed has excluded |
| load-bearing | relations whose removal loses an answer or an explanation |
| inert | relations that could go without loss |
| bridges | for each open question, the smallest additions that would answer it |
| gain per 100 words | answers and explanations gained, for the length |
| surface | connectives and inferential eRST relations per unit, for comparison |

**The measures are tested by attacks with known answers** (`dens stress`): add connectives between unrelated neighbours;
repeat everything; pad with true, unconnected facts; remove one load-bearing relation; shuffle the units. The first three
must not raise any manifest measure. The fourth must lower one. The last may change *when* things become available and never
*what* is available at the end.

**K(t) describes what is on offer, not what anyone takes up.** That is a separate, empirical question.

## 6. Construction

The same graph runs the other way.

1. `dens plan` finds the smallest set of claims and relations that answers the chosen questions for the declared audience, and
   orders it so that premises come before what uses them (`direct`), or so that the thing to be explained comes first
   (`reveal`). It lists the questions to leave to the reader.
2. Someone writes the prose, tagging each line with what it is meant to carry: `{c_same R_same} so both can be given one path,`
3. `dens verify` holds the prose to the graph. It fails if a planned relation is never carried, if a line leans on something not
   yet available, if a connective joins lines whose tags hold no relation, if something contradicted is said, or if a
   chosen question is still open. It warns about conditional links with no hedge, and about a transfer question that the plan left
   to the reader and the text answers.
4. Editing or reordering is checked by running it again.

**What `verify` can't do is read.** It trusts the tags. A line tagged with a relation it doesn't express will pass. The guard is
the second annotator, who maps the finished prose without seeing the tags, so constructed text goes back through the analysis.

## 7. How the annotation was done, and what that is worth

Two fresh language-model sessions per text for D; one author and one reviewer for M; the author wrote U, and the reviewers
criticised it. Agreement is reported on first submissions. All annotators here are sessions of one model, so agreement shows
that the guidelines are followable and doesn't show that they are right. No person has annotated anything yet.

The predictions were written down first ([PREREGISTRATION](PREREGISTRATION.md)). Changes after that are logged in the
[journal](JOURNAL.md).

## 8. Terms that are easy to misread

- **Licensed** means derivable from what is on offer. It doesn't mean understood.
- **Density** here is relative to a declared audience and a set of questions. Without those it isn't defined.
- **Verified** is about U's evidence. **Valid** is about the file format.
