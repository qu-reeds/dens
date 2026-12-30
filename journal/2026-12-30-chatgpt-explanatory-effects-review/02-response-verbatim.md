I've now read [PR #3 at 28cb456](https://github.com/qu-reeds/dens/pull/3), including the Lean definitions and proofs, both executable semantics, the generated case slices, the Python bridge, the construction experiment, the tests and the [research journal](https://github.com/qu-reeds/dens/blob/28cb456/journal/2026-12-30-checked-effects.md).

**My assessment has improved, although I think the most important research question remains open.**

The calculus is considerably more thoughtful than the summary suggested. In particular, it contains an answer to one of my earlier objections about counting explanatory witnesses. There are also some quite revealing limitations which become apparent when you experiment with the implementation.

I ran additional experiments against the actual PR #3 Python projection, including 440 prefix comparisons, modified discourse graphs, alternative explanations and a small experiment in discovering editorial opportunities without consulting the question set.

[**dens_probes.py**](sandbox:/workspace/scratch/1b8175fc2587/pr3/dens_probes.py) contains my reproducible experiments.

I verified that the generated Lean case slices reproduce byte-for-byte. This environment doesn't have Lean or Lake installed, so I inspected the proof sources but couldn't independently rebuild them or repeat the axiom audit. My additional experiments are Python-side results. The script also supports replaying them through the compiled Lean checker using `--lean`.

# 1. What has actually been formalised?

The central object in [Kernel.lean](https://github.com/qu-reeds/dens/blob/28cb456/formal/Dens/Kernel.lean#L57-L100) is remarkably small.

```lean
structure State where
  facts : List String := []
  offers : List String := []
  used : List Rule := []
```

There are three operations.

| Operation | Meaning |
|---|---|
| `give p` | Make a proposition available |
| `offer r` | Introduce a possible dependency |
| `use r` | Establish an accessible, warranted instance of that dependency |

The distinction between the last two is important.

You can mention a relationship before its premises become available. You can also mention one which is erroneous. Neither occurrence means that the reader is entitled to use it.

A successful `use` checks that the rule exists, has the required evidence and assumptions, has been offered and has all its premises available.

There is a further restriction which I think is particularly good.

**Only an entailment can establish a previously unavailable proposition.**

A causal explanation, historical explanation, motivation or evidential connection requires its conclusion to be available already.

This makes the following distinction quite precise.

- Knowing the outcome and subsequently understanding its cause.
- Establishing the outcome by deduction.
- Encountering evidence which might support the outcome.

PR #1's forward closure blurred these distinctions.

The cost is that some quite legitimate reasoning, including prediction from causal knowledge and inference from evidence, is unavailable in this fragment.

That is an intelligible research decision, and the journal discusses it explicitly.

## A real empirical difference

In the skate case, under the strict reading with all scientific qualifications enabled, the original Python instrument licensed four answers. PR #3 licenses two.

The two lost answers concern the use of the nursery and why it was chosen.

The original instrument allowed the proposed historical explanation to establish use of the site. The new calculus requires independent access to the observation being explained. Under the strict interpretation that observation was only implied.

That is a genuine change in the theory of inference being modelled.

# 2. What the Lean proofs establish

I would divide the results into three categories.

## A. Substantive formal results

These are the parts I would retain and build upon.

| Result | What it establishes |
|---|---|
| [`checked`, `preserves`](https://github.com/qu-reeds/dens/blob/28cb456/formal/Dens/Kernel.lean) | Executable acceptance agrees with the typing judgment, and successful steps preserve the grounding invariant. |
| [`sound`](https://github.com/qu-reeds/dens/blob/28cb456/formal/Dens/Access.lean) | Given truthful inputs and semantically valid entailments, execution preserves truth. |
| [`bounded`, `boundedWitness`](https://github.com/qu-reeds/dens/blob/28cb456/formal/Dens/Bound.lean) | The executable bounded search agrees with an independently defined inductive account of derivability and accessible witnesses. |
| [`adequacy`, `compose`](https://github.com/qu-reeds/dens/blob/28cb456/formal/Dens/Effects.lean) | The relational interpretation agrees with execution and composes sequentially. |
| [`leftRegular`, `replay`](https://github.com/qu-reeds/dens/blob/28cb456/formal/Dens/Replay.lean) | Every successfully executed passage can be replayed on an extension of its resulting state without changing it. |
| [`Taxi.model`](https://github.com/qu-reeds/dens/blob/28cb456/formal/Dens/TaxiModel.lean) | Both selected Wend entailments really follow under a mathematical interpretation of the file and path problem. |

The bounded derivability result is particularly useful. There are two separately defined ways of describing what should be reachable under a reasoning budget, and Lean proves their agreement.

The final item is also worth emphasising. Codex has gone beyond attaching evidence identifiers to the Wend example. It has actually supplied a semantic interpretation and discharged the soundness obligation for the selected entailments.

That is the beginning of a much more interesting connection between executable subject knowledge and discourse.

## B. Results that follow quite directly from the representation

The headline [howTrue theorem](https://github.com/qu-reeds/dens/blob/28cb456/formal/Dens/Access.lean#L38-L60) is one of these.

It defines accessible explanatory information, relative to a query \(Q\), as

\[
\operatorname{Exp}_Q(s)
=
\{r\in s.\mathrm{used}\mid Q(r)\}.
\]

The theorem assumes that:

1. A rule was successfully used.
2. Its conclusion was already accepted.
3. The rule hadn't previously been used.
4. It satisfies the query.

It proves that

\[
A(s')=A(s)
\]

and

\[
\operatorname{Exp}_Q(s)\subsetneq\operatorname{Exp}_Q(s').
\]

This is very nearly a consequence of how insertion into a set works.

I don't mean that dismissively. It establishes that the representation admits the phenomenon you wanted to distinguish, and protects that distinction against future changes to the implementation.

But it doesn't yet explain what makes an explanation illuminating.

**The theorem establishes the possibility of explanatory enrichment once you've specified what constitutes enrichment.** The intellectually difficult work remains in specifying the right observations of that enrichment.

There is a further subtlety. Truth under a fixed interpretation is independent of the reader state by construction. `howTrue` itself establishes equality of the accepted fact lists. The separate soundness theorem supplies the connection to semantic truth under its assumptions.

## C. Genuine domain results with limited scope

The [film model](https://github.com/qu-reeds/dens/blob/28cb456/formal/Dens/Domain.lean) contains actual proofs that:

- The packed encoding can be decoded under the stated arithmetic assumptions.
- Both representations perform the same six-hop walk.
- Packing is unnecessary for whole-word emission in that example.
- Two entries can emit identical bytes but lead to different destinations.
- The packed representation fits into a payload budget where the split representation does not, precisely when \(4n\le b<8n\).

These are meaningful results.

However, the calculus's rejection of the original false *so* deserves a precise reading.

```lean
theorem falseSo :
    run u {} ([.give "c_pack", .give "c_hop"] ++
      present X_enable) = none := by decide
```

That fails because the supplied `X_enable` record has status `contradicted`.

The separate mathematical counterexample establishes that packing is unnecessary for the whole-word behaviour. The bridge relies on an adjudicator having connected the prose to that particular interpretation.

This is exactly where an AI-assisted instrument would need to do additional work.

# 3. The best part of PR #3 is slightly buried

I think [Questions.lean](https://github.com/qu-reeds/dens/blob/28cb456/formal/Dens/Questions.lean) is more interesting than the headline theorem.

It introduces a parameterised observation of witnesses.

```lean
def visible {α : Type} (key : Rule → α)
    (q : Query) (s : State) (k : α) :=
  ∃ r, access s q r ∧ key r = k
```

In effect, you choose which distinctions between explanations matter.

Consider the two reasons for packing the mibz2 entry.

- More entries can fit into the same cache capacity.
- Both fields can be obtained in one memory read.

Both explain the same decision.

Now ask three different questions about the change from having one reason to having both.

| Observation | Has anything changed? |
|---|---|
| Is packing explained at all? | No |
| Which reasons for packing are available? | Yes |
| What additional circumstances about memory access can we now reason about? | Potentially |

Codex has proved both the strict enrichment result and the equality result for the first two observations, on the very same transition.

That is a good answer to my earlier criticism that the machinery might simply count proof objects.

It recognises that explanatory improvement depends on **which differences are observable**.

There is still a limitation. The key is supplied externally. The program doesn't discover which distinctions matter.

I tested that by duplicating an existing packing rule, preserving the premises, conclusion, evidence and type, and changing only its identifier.

The projection reported a new explanatory gain.

A suitable observation key can eliminate that spurious gain. The default witness view retains it.

This leaves a genuinely worthwhile mathematical problem concerning equivalence of explanations.

# 4. Can an already accepted proposition become more significant?

Yes, in several distinct senses. There is also a fairly sharp boundary.

| Phenomenon | PR #3 |
|---|---|
| Acquire a reason for an accepted proposition | Yes |
| Acquire a second reason for it | Yes |
| Acquire an outgoing consequence involving it | Yes |
| Connect several earlier observations through a common mechanism | Yes |
| Expose an intermediate result to reduce derivation height | Yes, in the bounded semantics |
| Treat two explanations as equivalent under a chosen observation | Yes |
| Discover a new interpretation of an old statement automatically | No |
| Reconsider the relative merits of competing explanations | No |
| Make a forgotten fact salient again by repeating it | No |
| Retract an accepted explanation following a correction | No |
| Recognise that a callback has taken on a different meaning | Only if a new semantic relationship is supplied |

The documentary example deserves some credit here.

In [Skate.reveal and Skate.linksOnly](https://github.com/qu-reeds/dens/blob/28cb456/formal/Dens/Examples.lean#L65-L117), Codex explicitly constructs a state with four observations and then discloses only relationships between them.

```mermaid
flowchart TD
    A["Warmer water"] --> B["Faster development"]
    B --> C["Repeated use of the site"]
    B --> D["Accumulation of egg cases"]
```

All four propositions are initially accepted. The use of the site and the accumulation of cases subsequently acquire a common explanatory premise.

Lean proves that the shared explanation property becomes true whilst the fact list remains identical.

The actual observed scene supplies some additional facts too. The journal clearly distinguishes that scene from the controlled intervention.

This is a successful formalisation of one version of your positive insight.

### A limitation I think deserves much more attention

Look closely at the kernel's `ready` function.

It consults:

- The domain theory.
- The offered rules.
- The accepted facts.

**It never consults `s.used` to determine whether another rule may be applied.**

The very component which records enriched explanatory understanding has no influence on the admissibility of subsequent kernel actions, except insofar as the action that produced it also introduced a fact.

This implies a stronger result than the PR explicitly discusses.

Take two kernel states with identical facts and offers, but different sets of used witnesses. Every subsequent action sequence has the same success or failure behaviour from either state, and produces identical subsequent facts and offers when successful.

That follows by induction from the definitions of `ready`, `step` and `run`. I haven't machine-checked that additional theorem.

The two states can be distinguished by observing their witnesses. Their explanatory differences cannot themselves enable further kernel operations.

I think this is **the most important mathematical limitation of the current formulation**.

Your notion of seeing *how true* something is seems especially powerful when the explanation makes one capable of subsequently doing something one couldn't do before.

# 5. Repetition, callbacks and the algebra

My earlier assessment of the left regular band result needs refining.

The theorem is genuinely stronger than simple duplicate elimination.

For executable passage denotations it proves

\[
XYX=XY.
\]

A sequence of disclosures, followed by further disclosures, followed by a replay of the first sequence, has exactly the same denotation as the first two sequences alone.

This follows from the monotone state and the replay theorem. It is a proper general result about the operational semantics.

It also gives us a precise counterexample to the suitability of that state as a complete model of writing.

Consider this original miniature:

> The key was still in the door.
>
> The locksmith explained that this particular lock could only be operated from one side. The room had been locked from within.
>
> The key was still in the door.

The first occurrence is an observation. The final occurrence can function as the payoff.

If the final sentence discloses exactly the same proposition as the first, the kernel has no way to distinguish its contribution from deleting it.

The event history retains the repetition. The semantic state discards its contribution.

You could assign a new explanatory witness to the final sentence, of course. But then the interesting interpretive operation has been performed by the annotator.

## A surprising exception concerning repetition

I found something more promising in the bounded semantics.

Suppose the Wend reader has derived the general naming principle from two supplied premises. Its derivation height is one.

Then give them the task of applying that principle to another naming scheme. That requires another step.

I constructed two histories.

| | History A | History B |
|---|---|---|
| Establish the naming principle by inference | Yes | Yes |
| Next disclosure | Repeat an existing premise | State the derived principle explicitly |
| Accepted facts | Identical | Identical |
| Offered rules | Identical | Identical |
| Used witnesses | Identical | Identical |
| Height of the principle | 1 | 0 |
| Can apply the principle within budget 1? | No | **Yes** |

This actually works against the PR #3 projection.

The reason is that [Bound.lean](https://github.com/qu-reeds/dens/blob/28cb456/formal/Dens/Bound.lean) and the [Python search](https://github.com/qu-reeds/dens/blob/28cb456/src/dens/effects.py#L92-L108) distinguish explicitly given facts from derived facts.

Stating the principle makes its height zero.

That is a very interesting effect for writing. It offers a formal explanation of why explicitly articulating an intermediate conclusion can help despite its being logically redundant.

It also reveals that `(facts, offers, used)` is insufficient as a complete state for predicting subsequent **bounded** accessibility. The bounded evaluator additionally needs to know which facts were given.

The left regular band theorem remains valid for the kernel denotations it concerns. It doesn't capture all the information used by the bounded evaluator.

I would develop this distinction further.

# 6. Does the reasoning budget actually do anything in the observed passages?

This was probably my most surprising experimental result.

I evaluated all four observed cases from PR #3, under both disclosure readings and both assumption settings, at reasoning budgets of zero, one and three.

Across **440 case-prefix configurations**, including the audience priors, I found:

- Every available fact had minimum derivation height zero.
- Every available witness had minimum height one.
- Increasing the budget from one to three made no difference whatsoever to the recorded accessible facts, witnesses or answers.

For the charitable readings with all scope assumptions enabled:

| Passage | Budget 0 | Budget 1 | Budget 3 |
|---|---:|---:|---:|
| mibz2 false *so* | 2 | 2 | 2 |
| mibz2 published | 3 | 5 | 5 |
| Wend original | 2 | 8 | 8 |
| Skate | 2 | 7 | 7 |

The numbers are questions licensed, with the same questions used at each budget within a case.

This is a consequence of how comprehensively the observations and intermediate conclusions are already supplied in the maps.

It means the implemented theory of multistep derivability is receiving almost no exercise from the observed passages in this experiment.

The separately constructed Wend account does reach height two.

But even there I found something instructive.

[Line 13 of the constructed account](https://github.com/qu-reeds/dens/blob/28cb456/experiments/effects/wend.dens.md#L13) reads:

> To keep the parts apart, choose a field that must differ between sources.

It carries the tag `{R_rule}`.

I changed only the tag to `{c_rule R_rule}`, crediting the passage with explicitly stating the principle as well as explaining it.

| Identical prose | Minimum height of subsequent transfer answer |
|---|---:|
| Original annotation | 2 |
| Revised annotation | 1 |

Both annotations pass the pilot verification without warnings.

I think the second is a plausible interpretation of the actual sentence.

The amount of reasoning assigned to the reader is therefore sensitive to a semantic annotation decision that has yet to be independently validated.

The formal budget is well defined. Its relationship to reading difficulty remains entirely open.

# 7. Does eRST materially affect the reader's derivations?

I repeated my earlier intervention on the actual PR #3 implementation and added two further controls.

| Intervention | Result |
|---|---|
| Change the published mibz2 *so* from causal result to purpose | Audit changes from warranted to mistyped. The complete request sent to Lean is identical. |
| Remove the semantic mapping of that edge | The packing witness disappears, although the discourse edge remains. |
| Remove both secondary eRST edges from the skate case, along with their signals | The complete request sent to Lean is identical. |
| Change a structurally valid attachment in Wend so the mapped causal span ends one unit later | The corresponding witness becomes accessible at `e14` instead of `e13`. Final state unchanged. |

The last intervention is a synthetic structural test. I am not proposing it as a better linguistic interpretation.

The conclusion is fairly precise.

**eRST can affect when a dependency becomes available through its span structure. Its relation labels do not currently determine which derivations the kernel licenses.**

That is by design. The separation of rhetorical relations from truth-conditional or causal relations is correct.

But currently the correspondence map provides almost all the semantic intelligence.

The architecture is effectively:

```mermaid
flowchart TD
    D["eRST parse"] --> A["Disclosure anchors"]
    D --> B["Rhetorical audit"]
    M["Semantic mapping"] --> A
    M --> B
    U["Grounded knowledge"] --> B
    U --> C["Typed actions"]
    A --> C
    C --> K["Lean kernel and bounded search"]
    K --> W["Accessible facts and witnesses"]
```

The SDRT research in the journal is sensible and accurately circumscribed. It borrows the distinction between discourse evidence and domain relationships. There is no implementation of defeasible attachment reasoning, discourse accessibility constraints or semantic interpretation inference.

That is where a substantial part of the research opportunity remains.

# 8. Can it suggest something worthwhile that its questions didn't anticipate?

**The present planner doesn't independently do this. The existing machinery can be used to build something that does.**

I tried this.

I removed the question set before selecting candidates and enumerated every undisclosed rule in the domain model that could become usable without supplying a new factual premise.

I then restored the original questions to see which candidates the existing evaluation would reward.

Two particularly interesting opportunities emerged.

## Opportunity A — Wend's missing equivalence

The original wording tells the reader that a collision happens *sometimes*.

The existing domain graph contains an unused rule `R_when` which establishes something considerably more informative.

> With the fixed filename, two parts collide **if and only if** their pickup months agree.

This rule is absent from the plan even when the planner is given all ten original questions.

I introduced it into the interpretation.

The number of questions answered remained identical.

But the original instrument's remaining competing explanation, that overwriting comes from doing things in the wrong order, was eliminated by the newly available claim according to the supplied rival specification.

I would suggest this sentence:

> The pickup month is the only thing that varies in the path. Two parts collide exactly when their pickup months match. Reversing the writes changes which part survives.

There is an editorial distinction here which seems valuable. The reader acquires the ability to discriminate between the conditions responsible for a collision and those responsible for its consequences.

That distinction was invisible to the question count.

### There is even a mathematical issue hiding here

The general interpretation of `p_fixed` in [TaxiModel.lean](https://github.com/qu-reeds/dens/blob/28cb456/formal/Dens/TaxiModel.lean#L15-L24) says that at a given pickup month, the path is independent of the source.

That is enough to prove that matching pickup months produce a collision.

It is insufficient to establish the converse.

Consider a naming function that returns one constant path for every month and source. It satisfies source independence. Different pickup months still collide.

I checked both functions over a small finite model.

| Naming function | Independent of source | Collision iff pickup months match |
|---|---|---|
| Actual fixed naming scheme | Yes | Yes |
| Constant path | Yes | No |

The concrete `Taxi.collision` theorem proves the stronger result for the actual naming function.

To extend the general semantic model to certify `R_when`, the model would need to retain the injectivity of the pickup-month component.

This is precisely the kind of productive interaction between editorial discovery and mathematical investigation that I would encourage.

The proposed improvement in prose reveals a distinction the current abstraction has discarded.

## Opportunity B — A much better explanation of the mibz2 dictionary

This one interests me even more.

I performed a separate, simple search over the recorded banana table. It had no access to any questions, rhetorical annotations or domain relation IDs.

I asked which columns fail to determine other columns, looking for pairs of rows that agree on one property while differing on another.

It found these pairs.

| Starting row | Bytes emitted | Next row |
|---:|---|---:|
| 13 | `a banana,` | 1 |
| 14 | `a banana,` | 2 |
| 1 | A space | 12 |
| 2 | A space | 13 |

The first of these distinctions also exists as the Lean theorem `sameBytesDifferentDest`. It hasn't been developed into an editorial opportunity in the case's question set.

Here's how I would use it in the film.

> Rows 13 and 14 both write “a banana,”. One lands on row 1, the other on row 2.
>
> We can share the word. We still need to remember where each journey ends.

Now introduce the dictionary code and the destination index.

Suddenly the representation has a reason to have exactly those two components.

The viewer can understand:

- Why storing repeated words is wasteful.
- Why a dictionary is appropriate.
- Why the dictionary code alone cannot describe a hop.
- Why an entry needs a separate destination.
- What is subsequently being packed into 32 bits.

I think this is a particularly good candidate for what you mean by manifest density.

The explanation is grounded in two existing example rows. It makes several representation choices intelligible simultaneously. It also gives a filmmaker something exceptionally simple to show.

I would genuinely consider this edit for the film.

The current calculus can verify much of the account once encoded. My little search demonstrates one way of discovering the material for it.

The remaining creative judgement about its editorial value is mine.

# 9. What the algebra tells us, and where I'd stop pursuing it

The [quantale investigation](https://github.com/qu-reeds/dens/blob/28cb456/formal/Dens/Effects.lean) is mathematically responsible.

The unrestricted relational quantale is standard. The more relevant contribution is identifying the concrete algebra of the executable fragment and showing why the proposed partial join fails.

For example, consider the identity passage \(1\) and a passage \(g\) that establishes some fact.

On an empty state they have different outputs, so their union isn't deterministic.

Now post-compose both with \(g\).

\[
1;g=g
\]

\[
g;g=g
\]

Their union is now deterministic.

Thus the proposed partial join can be undefined before composition and defined after it. This violates the requirement that distribution preserve definedness.

That is a worthwhile negative result. It excludes a tempting design.

I would leave further quantale development alone until you've settled what kind of explanatory and cognitive effects you actually want to compose.

The present algebra faithfully reflects the assumptions of the current state representation. Some of those assumptions are precisely what the next investigation ought to challenge.

# 10. My recommendation for the next research step

I would make the next investigation about **what a reader becomes able to distinguish**.

This seems to me to offer a stronger formulation of your original idea.

A reader may already know that a program overwrites files, that a skate climbs a mountain, or that a compressed representation saves memory.

An illuminating explanation enables them to distinguish circumstances in which those things would happen, circumstances in which they wouldn't, and which features of the situation are responsible.

That gives us something to formalise which is much less vulnerable to annotation inflation.

## A. Move from witness availability to reasoning capability

Keep the existing calculus as a trusted base.

Introduce an explicitly defined family of reasoning tasks \(T\), including tasks generated independently of the passage annotation.

For example:

- Predict the result of changing a component.
- Identify the condition under which an operation fails.
- Distinguish two rival mechanisms.
- Construct a counterexample.
- Apply a principle to a fresh example.
- Explain a previously unrelated observation.

Define the minimum cost of a successful warranted derivation of a task as

\[
c_\Gamma(t)
=
\min_{\pi:\Gamma\vdash t}\operatorname{cost}(\pi),
\]

taking the cost to be infinite when no derivation is available.

Then define

\[
\mathcal C_b(\Gamma)
=
\{t\in T\mid c_\Gamma(t)\le b\}.
\]

A stronger positive explanatory result would be

\[
A(\Gamma)=A(\Gamma')
\]

while

\[
\mathcal C_b(\Gamma)
\subsetneq
\mathcal C_b(\Gamma').
\]

The requirement I would add is that the newly available task must make use of the explanatory structure in a way that isn't reducible to asking whether the new witness exists.

That is the distinction between asking:

> What reason were you given for the destination index?

and asking:

> Could we remove the destination index and recover it from the dictionary code? Show me why.

The second demands an operation on the explanation.

## B. Allow witnesses to become premises of further reasoning

At present the calculus can give you a fact, or a relationship between facts.

I would investigate judgments in which possession of a particular kind of relationship licenses another operation.

For example, a demonstrated failure of a functional dependency could license rejection of a proposed representation.

\[
\frac{
  f(x)=f(y)
  \qquad
  g(x)\ne g(y)
}{
  \nexists h.\ g=h\circ f
}
\]

This is a real mathematical principle.

In the film, \(f\) can be the emitted word and \(g\) the destination. Two rows with the same word and different destinations demonstrate that no function of the word alone recovers the destination.

The example from the table is an explanatory witness which supports a further inference about representation design.

That makes the acquisition of an explanatory witness operationally consequential.

It also gives the system a reason to **search for** particularly informative pairs of examples.

I would start with a handful of such reusable mathematical schemas in the software cases, where independent checking is possible.

## C. Introduce a separate model of accessibility

I would retain the monotone grounded knowledge store and introduce another component that represents current accessibility.

For example:

\[
\Gamma=(A,O,W,H,F)
\]

where \(H\) is disclosure history and \(F\) is a representation of current discourse focus.

Investigate how the accessibility cost of retrieving a premise depends on:

- Its most recent activation.
- Its location in the discourse structure.
- Whether it remains part of the current topic.
- Whether the writer explicitly refers back to it.
- Whether it has been re-expressed in the representation required for the next inference.

This is where I would bring eRST much more centrally into the mathematics.

A callback could change \(F\) while preserving \(A\), \(O\) and \(W\).

The proposed semantics of a rhetorical relation could constrain the retrieval of a premise without determining its truth.

That preserves the original separation between discourse and domain knowledge whilst giving the discourse structure genuine computational work to do.

These are hypotheses about accessibility. Their parameters and effects would need experimental validation.

# 11. A discriminating experiment I would actually run

I would start with the mibz2 representation, using the two matching banana rows.

Prepare four versions of the explanation, matched as closely as possible for length, linguistic quality and technical detail.

| Version | Treatment |
|---|---|
| A | Original description of the packed entry |
| B | Explicit explanation of dictionary sharing and cache capacity |
| C | Worked contrast between rows 13 and 14, showing identical output and different destinations |
| D | The same worked contrast as C, with the key observations separated and no explicit return to them when the representation is introduced |

Before drafting, reserve an independent set of transfer tasks which neither the writers nor the planning system receives.

For example:

1. Given a new pair of rows that emit identical words, determine whether their complete entries can necessarily be shared.
2. Given a proposed representation containing only a dictionary code, construct a situation in which decoding fails.
3. Predict which properties survive moving the two fields into separate arrays.
4. Decide what changes if each distinct word happens to have a unique destination.
5. Explain why two equal-length words needn't be interchangeable.

Compare three predictive models.

- PR #3's existing witness and proof-height semantics.
- An extension in which explanatory witnesses support further reasoning.
- That extension augmented with discourse-sensitive retrieval and callbacks.

Then test blinded human readers, using a between-subject or appropriately counterbalanced design, recording transfer accuracy, time and explanations of answers.

The discriminating predictions are important.

| If this happens | What it suggests |
|---|---|
| C outperforms B on unfamiliar representation problems | A concrete distinguishing witness provides transferable understanding beyond a stated rationale. |
| C outperforms D despite identical final semantic content | Disclosure arrangement or retrieval accessibility matters beyond cumulative closure. |
| B and C perform equivalently | The proposed extra value of the contrast is unsupported in this setting. |
| PR #3 predicts performance as well as the extensions | The additional semantic machinery hasn't justified itself. |
| A competent unassisted writer consistently matches the system at equal length | The constructive contribution remains unestablished. |

I would also require a comparison with an ordinary LLM editor given the same source evidence and word budget.

Otherwise it will be very difficult to establish whether the annotations and formal machinery are paying for themselves.

# 12. My overall verdict

| Aspect | Assessment after reading PR #3 |
|---|---|
| Mathematical care | Good |
| Faithfulness to your positive “how true” distinction | Good within the chosen abstraction |
| Semantic grounding of the software examples | Promising, especially Wend |
| Treatment of explanatory alternatives | Better than I previously thought |
| Treatment of repetition and callbacks | Incomplete, with an interesting exception for explicitly supplying derived premises |
| eRST's contribution to inferential semantics | Still peripheral |
| Evidence of human cognitive validity | Absent |
| Autonomous discovery of editorial opportunities | The major missing contribution |
| Value as a foundation for further research | Substantial |

I don't think Codex has merely gone through the motions. There are several decisions here that reflect genuine engagement with the problem, particularly the distinction between offers and uses, the observation-dependent equivalence of explanations, the separate bounded semantics, and the counterexample to the proposed effect algebra.

I also think there is a danger of spending another month proving increasingly elegant properties of an abstraction whose most important semantic decisions are still being made by the annotator.

The most promising result of my own investigation was that little pair of banana rows.

**Two rows write the same word. They go to different places.**

From that small observation you can recover a reason for the structure of the data, the separation of information within it, the opportunity for compression and the limitation of that compression.

That is a compelling example of the economy of good exposition. The material was already there, even in the Lean repository. What was missing was a way of recognising its explanatory potential and putting it to work in the writing.

I would make that the next objective of dens.
