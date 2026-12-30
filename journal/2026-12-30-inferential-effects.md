# How true: towards a type-and-effect calculus for discourse

**Date:** 30 December 2026 (continuation of the discussions of 29 December)  
**Status:** research direction and proposed formalisation; no calculus or empirical result is claimed yet.  
**Preceding entry:** [Manifest density: exposition, the reveal and the disclosure of causal and inferential structure](2026-12-29-manifest-density.md).

## 1. The change in direction

The originating idea of manifest density was that the intellectual and dramatic force of a reveal might arise from the way it makes logical and causal connections perceptible. A nature documentary can take a behaviour whose existence is already known to the viewer and explain it through the organisation of a mechanism, its historical formation and its relations to other behaviours and environmental conditions. The resulting understanding is not simply a fuller inventory of facts. The facts acquire a different significance in relation to one another.

The immediate project was to investigate this using Enhanced Rhetorical Structure Theory (eRST), preserving a distinction between the rhetorical structure of the discourse and the substantive structure of the world it purports to explain. On 29 December the discussion moved towards a more constructive question: could an executable analysis of rhetoric eventually be part of a general-purpose way to evaluate *and construct* manifest density?

The software deliverable was clarified in the evening: a reusable eRST analysis pipeline, with executable parsing where feasible and a repeatable LLM annotation workflow where semantic interpretation cannot reliably be automated. This is not a commission for three isolated essays or plots. The three settings are test cases for a general instrument:

1. **Blue Planet III, all six episodes.** Investigate how observable behaviours, biochemical and physiological mechanisms, evolutionary history and ecological processes are connected and disclosed in documentary exposition. Preserve the timed visual and verbal order of disclosure. Neither the strength of a particular scientific claim nor the documentary's dramatic effectiveness is to be assumed.
2. **The original Wend taxi tutorial.** A motivating negative example of prose experienced as voided, low-density slop. Recover the actual dependencies in the program and ask which the tutorial manifests, which it obscures, and which connections its prose merely suggests. Poor writing is a motivating observation, not a gold label that the instrument must reproduce.
3. **The social-drafting case study for the mibz2 explanatory film.** The actual social posts and their preceding drafting dialogue constitute the third corpus. Map explanatory claims and relations in the posts to the implementation and algorithmic ground truth; trace the revisions that made those relations perceptible or corrected unsupported ones. This is independent of the Wend tutorial, not a history of revising it.

A comparative pilot should establish whether the instrumentation can handle these settings before generalising. The scope includes the whole documentary series, the pinned tutorial and the actual authored posts, not just an arbitrarily selected anecdote from each.

## 2. From eRST to a mathematical object

The immediate practical issue was whether a better eRST parser could be made without training a new model. There are several distinct pieces of such a system:

- deterministic construction and validation of graph structure, including legal relation labels, valid endpoints, primary tree constraints, secondary edges and signal anchoring;
- automatic parsing of primary RST structure and candidate linguistic signals using existing models;
- LLM-assisted interpretation, proposing and revising structured annotations, especially implicit connections and secondary relations;
- independently grounded domain models and evidence, for which neither rhetorical annotation nor a plausible LLM justification is sufficient.

A comparison of a rules-only baseline, an existing neural parser, and a tool-assisted LLM annotator is more informative at this stage than assuming any particular strategy wins. The [eRST paper](https://aclanthology.org/2025.cl-1.3/) itself reports a very low fully correct secondary-relation score (0.030 for its DMRST + DisCoDisCo + AMALGUM configuration in Table 8). This is a reason to investigate assisted parsing, not a claim about the accuracy of all contemporary systems or an upper bound on automatic analysis. Use [GUM](https://github.com/amir-zeldes/gum/tree/master/rst) and the independent genre-challenge corpus [GENTLE](https://github.com/gucorpling/gentle), pin versions, distinguish development from held-out evaluation, and record possible pretraining contamination. Score segmentation, primary relations, secondary relations, and signal detection/anchoring separately. A high connective-detection score is not evidence of a high-quality discourse graph.

The next question, prompted by the day's work on storage effects, was more fundamental. Could an object of the kind eRST describes be expressed in an algebra, rather than only through natural-language descriptions of discourse? Louis's phrase for the proposed activity was:

> type-and-effect check a discourse

The analogy is with the [storage-effects algebra and effect quantales](https://csgordon.github.io/publications/toplas21/) considered in the software research, not an assertion that storage lifetimes and discourse interpretation are the same kind of phenomenon. In the storage investigation an operation transforms the representation, location or lifetime of a value, and the effects of operations compose. Here the conjecture is that a passage transforms an interlocutor's available understanding: what has been established, what may reasonably be assumed, and what relations can be seen and used.

There is prior work much closer to this problem than an analogy with programming languages alone. [Dynamic semantics](https://stokhof.org/wp-content/uploads/2017/06/groenendijk-stokhof_cc.pdf) treats linguistic meaning through changes to context. [Segmented Discourse Representation Theory (SDRT)](https://homepages.inf.ed.ac.uk/alex/pubs/iwcs4.html), developed by Asher and Lascarides, explicitly relates discourse organisation and rhetorical relations to logical forms, dynamic semantics and non-linguistic reasoning. It ought to be studied directly and compared with eRST before inventing a new account of compositional discourse semantics. The purpose of the proposed calculus is not to rediscover SDRT independently or to replace eRST's annotation standard. It is to determine what an appropriate formal semantics of *manifest understanding* might add to those frameworks, and how it could be made executable and amenable to proof.

## 3. An effect of discourse

The first answer in the discussion was that inference is an operation, and making an inference available is an effect of discourse. A passage may require understanding that has been established beforehand, supply facts or warrants, and enable a new derivation by bringing together material already introduced.

One can make a first, deliberately incomplete formalisation. Fix a domain theory `U` with explicitly identified propositions, rules, mechanisms, assumptions and evidence. Let `Γ` describe the reader's available state, and `p` a passage. A candidate judgment is

```text
U ; Γ ⊢ p : Γ′
```

It is read: under the domain model `U`, passage `p` is admissible in context `Γ` and produces context `Γ′`. An admissible interpretive judgment has a certificate pointing to the relevant text, the proposed interpretation and its warrant. This is not a proof that a real reader will acquire that state.

A sequential composition rule suggests itself:

```text
U ; Γ  ⊢ p : Γ′       U ; Γ′ ⊢ q : Γ″
─────────────────────────────────────
          U ; Γ ⊢ p ; q : Γ″
```

The simplest fragment of this idea can have an explicit finite set of preconditions and a set of additions. Passage `q` requiring `B` cannot be checked after a passage that establishes only `A` unless a permitted rule and its premises also make `B` available. As a toy example, an explanation first establishes a representation's memory footprint, then shows that it can reside in a cache of specified capacity. Given a checked hardware/cost premise, this makes the reduction in memory traffic under the relevant access pattern intelligible. It is not a proof of a wall-clock improvement.

A check against this fragment can distinguish between sentences that sound like they follow one another and an actual derivation. It can be implemented deterministically once the relevant semantic judgments are specified. It should also reveal an important limit: merely formalising "adds facts" and "checks required premises" would omit much of what motivated the study.

## 4. The correction: “how true”

At 00:12 on 30 December Louis objected to the characterization of inference effects as enabling, constraining or invalidating inferences, and drew attention to the following remark in a photograph:

> One often makes a remark and only sees later *how* true it is.
>
> Wittgenstein, 10 October 1914.

The emphasis is on *how*. The proposed effect should not be conceived principally as prohibiting invalid inferences or as the addition of individual facts to a knowledge store. It must also be able to express the positive phenomenon of a truth whose significance becomes manifest.

Consider a proposition `P` which already holds in the theory, and which the viewer already accepts. A subsequent explanation may leave the proposition's truth value unchanged while making available:

- a derivation of why `P` holds, rather than merely an observation of its truth;
- the intermediate conditions and mechanisms that account for it;
- the alternative cases in which it would no longer hold, or the assumptions under which it holds more generally;
- other observations which become jointly intelligible through the same mechanism;
- new consequences, ways to use `P`, and connections to facts introduced much earlier.

This is not necessarily an increase in subjective probability or certainty, nor a degree of truth in a many-valued logic. The point is the difference between establishing a proposition and understanding the structured reasons, scope and consequences of its truth. A reader may acknowledge `P` before the explanatory passage and afterwards see *how true* it is. Understanding has changed even when assent to `P` has not.

The documentary analogy thus becomes sharper. The viewer has seen an animal behave in an unfamiliar way; the statement of what happened can be accepted at once. The explanation of the mechanism may enable the viewer to see why the behaviour takes that form, how it depends on conditions, how it is related to other features of the organism, and how seemingly isolated observations participate in a wider process. Evolutionary and present-day mechanisms remain different explanatory questions. The presence of richer connections does not relieve the investigator of verifying them.

The same phenomenon is recognizable in mathematics. It is possible to know that a theorem is true, even have a proof of it, then encounter another account that explains why the theorem is a special case of a more general structure or why it is related to a theorem in a different setting. The theorem does not acquire a second Boolean truth value. A larger portion of its inferential significance becomes available.

This is the proposed positive conception of inferential effects, and the reason to investigate discourse as more than a set of admissibility checks.

## 5. What might the state actually contain?

A context consisting only of accepted propositions will identify cases that ought to be distinguished. If `Γ` is closed under all logical consequences, it may identify every explanation of an already-entailed claim with the unexplained claim. It would make logical omniscience an idealisation that eliminates the object of inquiry.

A more adequate model needs a distinction between truth in `U`, available derivations, and explanatory structures made accessible by the text. Consider a state of the form

```text
Γ = (A, W, J, O, H)
A : available propositions, observations and introduced entities
W : available warrants (proofs, evidence, mechanistic witnesses)
J : explicitly accessible, typed dependencies between those objects
O : unresolved questions, contrasts and alternative hypotheses
H : provenance and disclosure history
```

This is a proposal for a typed interface, not a final ontology. A proof object, observation, inductive warrant, causal model and rhetorical signal must not be conflated. `J` should record what sort of dependency is claimed and why it is warranted; not every dependency is a deductive implication. In particular, reconstructing a cause from traces is not the same operation as the cause producing those traces. A hypothesis may explain observed material without being uniquely established by it.

For a known proposition `P ∈ A`, let `Exp(Γ, P)` be a structured collection of relevant, accessible explanatory witnesses and dependencies, rather than a raw proof count. A possible effect of a passage is

```text
P ∈ A(Γ) ∩ A(Γ′)
Exp(Γ, P) ≼ Exp(Γ′, P)
Exp(Γ, P) ≠ Exp(Γ′, P)
```

where `≼` is a relation of explanatory enrichment to be investigated. This expresses the "how true" case without assigning numerical degrees to truth. For a simple monotone pilot, `≼` could be the inclusion of warranted dependency records up to a specified equivalence. A richer calculus may need a partial order of explanatory refinement, a distinction between alternative and complementary explanations, and operations for correcting or withdrawing an account. Do not posit a total order of explanatory quality in advance.

The question of how to measure enrichment remains open. The number of proofs of a claim is a poor proxy: proofs may differ only by redundant steps or implicitly depend on the same mechanism. Counting all reachable graph nodes rewards the addition of irrelevant statements. Use declared question sets, independently justified contrasts, proof or dependency equivalences and bounds on accessibility; assess quality of explanation by the consequences and discriminations made available rather than by a cosmetic rise in graph density.

In particular, compare the ability of a state to support a question under a declared reasoning budget, not the unbounded deductive closure of an ideal rational reader. Such a budget is a model parameter to vary and evaluate, not a claim that human understanding is reducible to a proof search cost.

## 6. Does an effect quantale fit?

There is a precise candidate algebraic object that can serve as a starting point. If `S` is a set of possible context states, a passage interpretation may denote a relation `Rₚ ⊆ S × S`. Relations with the following operations form a quantale:

```text
R ; T = { (s,u) | ∃ t, (s,t) ∈ R ∧ (t,u) ∈ T }
1     = { (s,s) | s ∈ S }
R ∨ T = R ∪ T
⊥     = ∅
```

Sequential composition is associative, the identity is a two-sided unit, and relational composition preserves arbitrary unions in either argument. An inadmissible input state may have no output. Competing admissible interpretations can be represented relationally without selecting one prematurely.

This mathematical construction is elementary and checkable. It does **not** establish that taking a union of possible transitions is the semantic operation needed for combining discourse, that all subtyping corresponds to relation inclusion, or that the relevant restricted class of representable interpretations is closed under arbitrary unions. Union here denotes possible transitions, not the assertion that incompatible readings all hold together. The effects might require a partial algebra, typed arrows between distinct contexts, index-dependent structure, scoped hypotheses, or a nonmonotonic account of correction. A finite monotonic fragment can be useful without forcing the final theory into it.

The important distinction is between algebraic laws of the underlying transition representation and adequacy of its interpretation. The former can be proved. The latter must be investigated through actual discourse.

## 7. A checked example from the film

In the mibz2 film drafting dialogue, the connection between packing a lookup entry into 32 bits and emitting a whole first-return word per hop became an occasion to interrogate the meaning of a linking phrase. The wide representation separates word codes from the row entries and can still retrieve and emit the entire word on a hop. Thus the packed representation is not necessary for that operation. The packed organisation has a different motivation, related to footprint and cache residency; any performance claim requires its own warrant.

This example is useful because the misleading connection is not a pair of individually false facts. The facts "entries are packed" and "a hop emits a word" can both hold. The unsupported move is to imply that the first is what makes the second possible.

Represent the distinction provisionally as:

```text
Packed(x)            -- representation property
WholeWordHop(x)      -- execution property
FitsBudget(x, b)     -- storage property for a specified budget
RequiresPacking     -- ∀ x, WholeWordHop(x) → Packed(x)
```

The wide path supplies a witness `w` with `WholeWordHop(w)` and `¬Packed(w)`, refuting `RequiresPacking`. The counterexample does not by itself refute every possible causal or performance claim about packing. The intended interpretation of the linking phrase must be made explicit. Check it against the actual implementation and grounded witnesses; do not manufacture a necessity claim if the language only warrants a weaker reading.

The positive explanatory alternative is to make manifest why the storage choice matters. Establish footprint for the packed and wide alternatives, the conditions under which that affects cache residency, and the distinction between semantics of a hop and the resource cost of representing it. A reader can then reason about an unpacked representation, a change in cache capacity, or a different size/shape of table. It is these newly available relations to an already understood operation that give the example its force.

This is a natural first case for a formal checker in Lean: a small representation model, a countermodel to the claimed necessity, and checked statements about those properties that really follow from the premises. It must be traced to the original social posts, prior dialogue and pinned code, not reconstructed as a fictional conversation. See the [social-drafting record](https://github.com/lmmx/mibz2/blob/cd9d5c51fcde14a1a34f096ae3f1b96729369d67/research/explainer-film/SOCIAL-DRAFTING.md). Preserve the actual authorship and order of revisions.

## 8. An executable architecture and research plan

Extend the existing `dens` pipeline rather than start another isolated essay. Keep the four layers established in the originating brief: discourse graph `D`, grounded account `U`, the correspondence `M`, and disclosure/reader state `K(t)` (represented provisionally by the sequence of `Γ` states above).

- **Annotation:** preserve standard eRST structures. Each rhetorical edge is a claim about a discourse relationship, not a proof of the underlying domain relation. Store machine-readable annotations, alternatives and signals in validated form. Use automatic parsing and assisted annotation where appropriate.
- **Interpretation:** an LLM or human annotator proposes formal claims, preconditions, witnesses and candidate effect judgments, tied to exact spans and provenance. Retain explicit uncertainties and alternative readings.
- **Formal kernel:** implement a small typed calculus and deterministic checker. Prefer a minimal executable specification and Lean proofs of the algebraic laws, preservation of represented warrants and composition soundness for the chosen fragment. Keep algorithms and semantic judgments distinct: an LLM's interpretation is an input, not a theorem of the kernel.
- **Grounding:** implement domain-specific proof/evidence adapters. Code-derived propositions may be checked by proof, verified reference implementations or discriminating test witnesses. The scientific case requires appropriate empirical warrants and hypothesis status, not treating an LLM-generated proposition or a paper's model result as a proved fact.
- **Evaluation:** use declared question sets and prior states, preserve when a fact or relation became accessible, compare alternative explanations and check countermodels. The results must allow the hypothesis to fail.
- **Construction:** given a desired explanatory outcome or question, search for a sequence of admissible disclosures whose composed effects make the required explanatory witness available. Consider other orderings, contrastive examples and missing prerequisites. Lower the checked account into prose with the author, preserving authorship and the intended emphasis; check the interpretation of the resulting prose again. The constructive objective is to make the underlying structure manifest, not only to reject an invalid passage.

### Bounded first implementation

1. Read SDRT, dynamic semantics and the eRST paper directly. Identify existing formal accounts of discourse updates, contextual inference and rhetorical relations. State which results can be reused, what is different about the explanatory significance problem, and what remains unaccounted for.
2. Implement a finite propositional or relational fragment supporting explicit proof/witness availability, scoped premises and typed links. Distinguish at least accepted truth, witnessed derivation and accessible explanatory dependency. Give this fragment operational and denotational semantics and prove the correspondence, sequential laws and chosen soundness theorem. Document precisely what the theorem assumes.
3. Run the kernel on the strongest small grounded examples from each setting. In the mibz2 case include the packing/whole-word contrast; in Wend include an actual implementation distinction that the tutorial must communicate; in Blue Planet III use a scientifically qualified reveal with timed disclosures and independently sourced warrants.
4. Construct fixtures with the same conclusion but different explanatory witnesses, identical rhetorical connectives but unsupported relations, different disclosure order, paraphrases preserving an effect, irrelevant padding and redundant alternative proofs. A worthwhile instrument must separate the first cases when appropriate and be insensitive to the latter forms of superficial inflation.
5. Test evidence/assumption changes and alternative explanations explicitly. A formal proof that a judgment is valid under a supplied model is not proof that the model accurately describes nature, nor is an increase in measured inferential accessibility evidence of actual reader learning until independently assessed.
6. Maintain a public journal of formalisation attempts, negative results, checked laws, test fixtures and reproducible measurement receipts. Keep private source material, quotations or reconstructible annotations requiring private access in the corpus repository. Retain compatible portable structural outputs in public only where appropriate.

A successful first result is a concrete calculus with checked examples and counterexamples, not the proof of a sweeping theory about all natural language. The long-term ambition is a general-purpose research and writing instrument that can recover, evaluate and *construct* manifest density: the emergence of the relationships that allow an understood fact to become more intelligible than it was before.

## References and continuity

- [Original research brief](2026-12-29-manifest-density.md), preserved unmodified from the originating commit.
- Zeldes et al., [eRST: A Signaled Graph Theory of Discourse Relations and Organization](https://aclanthology.org/2025.cl-1.3/), 2025.
- Asher and Lascarides, [Segmented Discourse Representation Theory: Dynamic Semantics with Discourse Structure](https://homepages.inf.ed.ac.uk/alex/pubs/iwcs4.html). This is a particularly important lead for the formal stage.
- Groenendijk and Stokhof, [Changing the Context: Dynamic Semantics and Discourse](https://stokhof.org/wp-content/uploads/2017/06/groenendijk-stokhof_cc.pdf).
- Colin S. Gordon, [Polymorphic Iterable Sequential Effect Systems](https://csgordon.github.io/publications/toplas21/), the effect-quantale lead from the storage research.
- [The storage-effects exposition in mibz2](https://lmmx.github.io/mibz2/blog/2026-12-29-pricing-an-implementation-by-following-its-values-through-memory/).
- Wittgenstein's remark dated 10 October 1914 as reproduced in the photograph supplied in the originating discussion. The proposal in §4 interprets that remark as a research motivation; it does not claim to establish Wittgenstein's own theory of discourse.

The working shift is from an algebra of what a text allows the reader to conclude to a calculus of what it makes intelligible. The former is a necessary component of the latter, not the whole of it.
