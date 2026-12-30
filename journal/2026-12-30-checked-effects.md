# What changed when the answer stayed the same?

30 December 2026 · laboratory record · [previous proposal](2026-12-30-inferential-effects.md)

## 1. Start from what the pilot already does

Local integration a5a7cc7 joins f8e08d2 and [PR 1](https://github.com/qu-reeds/dens/pull/1)
at 0713abe. Only the README needed reconciliation. No site branch or corpus run.
Read the [brief](2026-12-29-manifest-density.md), [method](../docs/METHODOLOGY.md),
[results](../docs/FINDINGS.md) and [corrections](../docs/JOURNAL.md) alongside the code.

In [disclose.py](../src/dens/disclose.py), a why-goal already requires a relation and
its premises. The timeline keeps disclosures, alternatives still live, apparent versus
warranted claims, and the last required unit of each map entry. But
`ground.closure` selects one best route, often just “given”, and
`explained.setdefault` retains one incoming relation. Neither can report a second
reason for a previously explained fact. Preserve the interpretations, the priors,
question alternatives and the strict/charitable distinction. Add a proof-relevant
record and check explicit uses in sequence. Keep the pilot intact as a comparator.

A substantive departure to test is to allow only `entails` to introduce a conclusion
by inference. For every other type require the conclusion too before recording the
link. This sacrifices some pilot predictions. It avoids treating evidence, a design
motive or a qualified historical account as a truth-preserving rule. In particular
the timeline can *mention* an unusable relation. A proof cannot *use* it yet.
A rule's scope belongs to a fixed run. Change assumptions by replaying.

## Reading notes and reuse boundary

- [Groenendijk & Stokhof, Changing the Context](https://stokhof.org/wp-content/uploads/2017/06/groenendijk-stokhof_cc.pdf),
  opening discussion and Figs 1–2. Reuse context change potential and successive
  application. Eliminating worlds inconsistent with an already accepted sentence
  does nothing. Their own move beyond elimination retains discourse items, including
  co-valued items. Here the extra objects are accessible arguments. No variable
  binding, quantification, reference resolution or claim of implementing their system.
- [Lascarides & Asher, SDRT](https://homepages.inf.ed.ac.uk/alex/papers/iwcs4.pdf),
  §§4.1, 5.2, example (8). For a veridical relation compose two segment updates
  and a relation-specific constraint. Explanation(α,β) entails cause(eβ,eα)
  in the interpreted logical form. The glue logic distinguishes discourse evidence
  cause_D(β,α) from this cause and defaults to an attachment defeasibly. This already
  handles a crucial distinction. Borrow the update/test structure and the separation
  of interpretation from content. Our M supplies an interpretation, and U adds a
  separate evidence check. No glue logic, right frontier, maximisation of coherence,
  correction or inference of attachment. Later reasons can point to earlier outcomes.
- [Zeldes et al., eRST](https://aclanthology.org/2025.cl-1.3.pdf), SDRT comparison
  and §3, especially Fig. 7 and pp. 34–36. Keep the primary nuclearity structure
  and restricted secondary edges (orphan markers or licensed morphosyntax) in D.
  Neither a U hyperedge nor the availability of an argument licenses a secondary
  edge. An eRST causal-result label does not assert an SDRT logical form in Lean.
  Pilot secondary annotations had no matches. The near-zero length-controlled
  connective correlation and the inconclusive Wend reader comparison are reasons
  to avoid treating signals or machine answers as understanding.
- [Gordon, Polymorphic Iterable Sequential Effect Systems](https://csgordon.github.io/publications/toplas21/toplas21.pdf),
  Def. 3.1. Partial binary join and partial monoid, distribution on both sides
  **including definedness**. The unit need not be bottom. Distinguish this from
  the stronger ordinary complete unital quantale of all relations. Test the image of
  the actual checker separately. No polymorphism, iteration operator or inference
  of human choices follows from these laws.

## 2. Executable judgment

[Kernel](../formal/Dens/Kernel.lean) and [Access](../formal/Dens/Access.lean),
Lean 4.19.0, standard distribution. For fixed U and assumptions, a context
is (A,O,W), accepted claim IDs, offered rule IDs, and used records. Lists retain
reverse first-insertion order, with membership as the observable set. A trace
outside the state records every event including repetitions.

| action | precondition | update |
|---|---|---|
| give p | permitted claim certificate | insert p into A |
| offer i | declared rule name, even if contradicted | insert i into O |
| use r | exact U record, permitted rule and endpoints, offered ID, all premises in A, conclusion already in A unless entails | insert conclusion into A and r into W |

A certificate needs nonempty cited evidence in the source registry and all its
scope keys enabled. Modelled and conditional records require a nonempty scope.
Hypotheses, unsupported and contradicted records fail admission. A registry is a
trust boundary. In particular, a scoped claim identifier must mean the qualified
statement. Scope keys are assumptions of the analysis, never credited as disclosures.
No combining runs with incompatible keys. Conditional inference in open discourse,
withdrawal and corrections are outside this fragment.

`checked` equates one successful executable step with the inductive typing judgment.
`invariant` proves preservation of justified membership and inclusion of all three
components on successful runs. `sound` separately assumes true initial facts,
true givens and validity of each admitted entailment under the chosen interpretation.
Then all final accepted facts hold. This does **not** assume that every declared
claim is true, or prove any empirical link from true endpoints. It does assume
the meaning of each ID is stable.

For any declared predicate Q on records, Exp_Q(s) = {r ∈ W(s) | Q(r)}.
`why p` and `consequence p` select explanatory kinds entering or leaving p.
`howTrue` proves strict inclusion for a fresh matching successful use whose
conclusion was known, with **equal A**, hence the same accepted truths in a fixed
model. `noGain` covers every give, offer and nonmatching use at that step.
`repeatUse` proves exact idempotence after success. These results concern sets
of records. They imply neither that every new ID is a new insight nor that an
unrelated fact can never help a later step. Compare named question answers too.

## 3. Which algebra?

[Effects](../formal/Dens/Effects.lean) defines the denotation independently by
folding relational composition over typing judgments. `adequacy` is the
biconditional with executable success, including absence of an output on failure.
`compose` sends list concatenation to relational composition (left first).

* All binary relations on a fixed S, ordered by inclusion, form a unital quantale.
  Lean checks the partial order, least empty relation, indexed arbitrary least
  upper bounds (including empty families), both distributivities, associativity,
  identity, zero and binary semilattice laws. The identity relates every state
  to itself. Empty means no reading succeeds. Union offers alternatives.
* Actual denotations form a submonoid of partial functions, with **more**
  equations. [Replay](../formal/Dens/Replay.lean) proves that every step can
  be replayed on every extension of its result. Induction gives xyx = xy,
  hence xx = x, a left regular band with identity. This uses the absence of
  destructive updates, absence tests and observable event counts. It fails
  as a description of full histories, where a repeat adds another event.
* In any theory permitting a given p, identity and “give p” disagree at
  the empty state. `noUpper` excludes even a deterministic upper bound by
  graph inclusion. A total join on these denotations cannot have that order.
  Compatible graph union as a partial join fails too. Write g for “give p”.
  (1 ∨ g) ; g is undefined, but (1 ; g) ∨ (g ; g) = g is defined.
  `definedness` proves the conflicting and compatible cases. This rules
  out that proposed Gordon algebra, not every possible effect abstraction.
  Union of interpreted alternatives must not pool their premises.

## 4. Bridge and first discrepancies

[Python](../src/dens/effects.py) loads Case including parent-shared U/Q/audience,
uses the existing validators, M anchors, audit and timeline and retains the original
answers under `pilot`. Repeated disclosures survive in the event log. At each prefix
search from givens (height zero) through offered rules. One layer costs one plus
the maximum prerequisite height, including the conclusion for non-entailments.
Keep all usable final steps, even when no cheaper proof results. Budget defaults
to 3, a search parameter. Exhaustion does not mean invalidity. No hypotheses
are promoted. Requiring every cited source is conservative, even when two papers
might instead be alternative warrants.

[Lean](../formal/Main.lean) takes JSON data, checks each attempted action from
the previous successful state and checks the accepted subtrace again from empty.
A failed probe is reported, never silently taken as proof. A passage **including**
a rejected attempt fails as a whole under `run`. Python checks every Boolean and
every prefix's three membership sets against Lean. This is differential checking
of supplied traces, not a verified compiler, completeness proof for search or
verification of source files. The case, evidence registry, scope glosses, mappings,
times, interpretation and question selection remain external inputs.

With all U qualifications explicitly assumed, at height 3 the first 15 tests
passed. On the charitable readings the four final goal sets agree with the pilot's
licensed sets. Under strict acts the skate loses q_site and q_used. In the pilot
T_site alone can establish use of the nursery from faster development. Here
a conditional history cannot introduce s_used. Its earlier disclosure was
only implied. This is a real difference in assumptions about reasoning.
With no scope assumptions even the charitable posted film draft loses q_pack
and q_wait. The footprint link R_fit remains. See the reproducible examples below.

## 5. From an ID to a witness

[Generated slices](../formal/Dens/Slices.lean) are projections of the actual
case certificates (including undisclosed alternatives). A test regenerates
them byte for byte. [Examples](../formal/Dens/Examples.lean) checks focused
traces by kernel reduction. These are small projections or interventions.
The previous section checks the complete observed maps.

**Film.** Checked the [drafting record](https://github.com/lmmx/mibz2/blob/cd9d5c51fcde14a1a34f096ae3f1b96729369d67/research/explainer-film/SOCIAL-DRAFTING.md#L1496-L1597).
053 is Louis's turn (possibly pasted), 054 ChatGPT's objection about enabling,
059 Louis's request for the packing rationale, 060 and 062 ChatGPT's revisions.
062 is the published wording in the case. At
[open.rs](https://github.com/lmmx/mibz2/blob/29ce1ebc82/src/open.rs#L3273-L3308)
the extra array changes the code lookup before spelling the word.
[Domain](../formal/Dens/Domain.lean) uses the six entries in
[witness.json](../cases/mibz2-post9/witness.json), destinations as ranks
in [0,1,2,12,13,14]. Unpacking works for any natural code and destination below
8, using unbounded arithmetic. Both walks emit the same six complete words and
visit the same ranks. Rows 13 and 14 emit equal bytes and land at 1 and 2.
The split walk refutes necessity. It does not refute a reading as juxtaposition,
or every performance hypothesis. The stronger necessity reading X_need is
*implied* in M. Rejecting X_enable itself relies on U's adjudication.
For the 4 versus 8 byte payload model only packed fits precisely for
4n ≤ b < 8n. This proves nothing about actual residency, misses or time.
R_why and R_why2 explain the same packing choice by capacity and combined load.
They are later rationales, not evidence of initial intent. The latter is a
controlled addition, absent from 062. Both answer the same disjunctive q_pack.

**Wend.** Checked [9fbaece, lines 211–242](https://github.com/lmmx/wend/blob/9fbaece/docs/site/tutorial/taxi-dataset.md#L211-L242)
and [0.6.1 receipt](../cases/wend-catch/witness.json). At one root, with faithful
formatting, the fixed path agrees iff pickup months agree. Including the
publication year-month separates distinct sources. January counts in the small
list model are 4 gathered, 3 early and 1 overwritten. [TaxiModel](../formal/Dens/TaxiModel.lean)
discharges Model.sound for both actual entailments in the slice for arbitrary
paired file situations, then instantiates it for January/February. The proof
uses the path comparison allowing matching pickups separately from the data
having a shared pickup. No universal claim about user code. Inspection also
found c_all carries a condition despite status supported. The bridge now
requires scope keys for **any** explicit conditions, even on individual claims.

**Skate.** The [preprint](https://doi.org/10.21203/rs.3.rs-11247248/v1)
(Hoff equation and nursery specificity passages) uses a 2.24 °C ambient
*nursery* baseline, not the deeper seafloor. Roughly 1 °C local warming
could take modelled time from about 10 to 5.5 years. The source shares
personnel with the programme. The independent [Galápagos study](https://doi.org/10.1038/s41598-018-20046-4)
reports proximity (58% within 20 m) and proposes incubation as a hypothesis
in another species. Neither establishes site selection by heat alone.
At e29 (2131.16 s) abundance bears on prior use, an evidential direction.
At e36 (2195.4 s) modelled faster development provides a shared **conditional**
reason for abundance and use, a historical direction. Lean's `reveal` splits
that unit into observations then links, keeping all facts fixed for the second
part. It proves the shared premise property becomes true. The actual e36
also supplies facts. The volcanic link T_warm arrives at e41 (2210.64 s).
q_risk targets exposure duration, not the unlicensed T_risk. Currents,
terrain and safety remain live in the pilot. Enabling all keys is a sensitivity
run on qualified U, especially for s_ten. It cannot repair the narration's
baseline mismatch. No claim about filmed images or phylogeny.

## 6. Constructing a passage

[Orderer](../src/dens/effect_plan.py) takes PR 1's plan for q_same, q_loss,
q_never and q_pickup. It scans the proposed moves for the first one that
actually succeeds at the current prefix. Within this monotone fragment an
enabled addition cannot disable another. This is scheduling a selected finite
pool, not optimal selection, writing or a search over all interpretations.
The pilot proposal stalls at R_over. The endpoint c_over is missing, since
PR 1 expected the causal rule to introduce it. Supply the independently
observed loss instead of weakening the rule.

In [the tagged experiment](../experiments/effects/wend.dens.md) first show
the collision, then the shared pickup and the path scheme. The two filenames
make the ambiguity inspectable. Show the count before accounting for replacement.
Finally switch which month goes into the filename. Direct construction can
derive c_same without stating it. Reveal construction first gives it and then
shows why. Both meet the four goals. The tagged passage adds R_free to make
the query explicit. Lines e7, e9, e11 and e14 meet the respective goals.
Removing c_over from the tags passes the pilot verifier and fails the new
check. The last answer follows at height two via R_rule and R_pickup. The
last line gives a strong hint. This is a construction check, not a blinded
transfer test. No independent annotation of this new prose was attempted.

## 7. Checking the search boundary

The first bridge could certify a proposed use without detecting that search
had omitted another one or misreported its height. [Bound](../formal/Dens/Bound.lean)
adds a second executable semantics for the search at a fixed prefix.
`Within` is an inductive judgment on the successful givens G, offered IDs O
and height n. A given is available at every height. At height n+1, a permitted,
offered entailment with all premises within n establishes its conclusion.
`bounded` and `boundedWitness` prove iff characterisations of the executable
layers for facts and usable records respectively. Non-entailments additionally
need their endpoint within n. `moreBudget` proves inclusion, `layerValid`
preserves grounding given admitted inputs, and `boundedSound` uses the same
external soundness assumptions. Layers are compared by membership, not order
or multiplicity. There is no claim of equivalence to arbitrary unbounded traces.

The executable independently recomputes heights, stopping at a fixed point
or the requested bound. The bridge compares these with the search and with
replayed membership. Probe handling, JSON, earliest-height bookkeeping and
Q evaluation are tested code outside the theorem. `known` on a new use means
known immediately before it, even in the same unit. `earlier` requires a
previous checkpoint. At budget one, delaying R_pickup to a later unit after
R_rule still fails to license the transfer. Giving c_rule explicitly succeeds.
This is a useful distinction between the effect of time and the effect of
exposing an intermediate premise.

## 8. When another proof changes nothing

[Questions](../formal/Dens/Questions.lean) exposes a distinction hidden by
a proof count. For any observation key k, compare the image of Exp_Q under
k. `visibleUse` gives the exact update. `redundant` proves equality when
the class was already visible. For the very step where `Film.richer` proves
strict gain, `Film.sameAnsweredWhy` proves equality when observing only
which claim has a reason. Projecting to the conclusion would thus be too
coarse as the *only* observation. A key may ignore IDs, retain distinct
premises and warrants, or be tailored to a question. No universal paraphrase
classifier is supplied. `Film.newConsequence` shows the outgoing case for
packing and capacity, both already known.

The CLI's `--focus` returns the direct record view. It separates the
pilot's explanatory kinds from other links such as evidence. It expands
shortest proofs of derived premises by decreasing height. For a given,
the shortest proof is just its disclosure, even when the reasons list is rich.
Thus the shortest proof can stay exactly the same across a reveal.

## 9. Reproduction

[Instructions and theorem index](../formal/README.md) ·
[receipt with the exact question sets and unit times](../experiments/effects/RESULTS.md).
`dens effects` is opt-in. Existing pilot commands keep their semantics.
A focused run of the 24 new tests and 27 original toy graph tests passed.
The separate axiom audit covers declarations in Dens including generated
theorems. The integration tests compare the generated Lean cases and the
receipt byte for byte. No reannotation, reader sessions, private subtitles,
episode inventory processing, parser benchmarking or publication was needed.

## 10. Final controls

A clean install and rebuild reproduced the receipt. Two gaps remained.
The U slices checked references to the stored software witnesses, while the
tiny domain models could have drifted away from the witness values. The
generator now also emits `recordedRows` and `recordedCounts` from the existing
JSON receipts. Lean checks bytes and destination rank for each layout and
every retained row, word lengths, payload sizes and the three January counts.
This checks agreement with the receipts, not Rust or Python refinement.

The observed skate prefix already had an evidential link. To isolate the
stronger intervention, `Skate.linksOnly` starts with four givens and **no**
offers or witnesses. Then three typed links explain faster development
and connect it to two earlier observations. The accepted list stays identical.
The integration test gains exactly q_many and q_site. A second control removes
the map entry for r4 from a copy of 062. The discourse edge remains, both facts
remain, the audit says unmapped and R_fit is absent. These are synthetic
interventions, not new readings of the sources.

Final focused checks passed with 26 effects tests and 27 pre-existing toy graph
tests. The audit examined 207 theorem declarations including generated ones.
This number is a build diagnostic, not a count of mathematical contributions.
