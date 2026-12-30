# Manifest density
## Exposition, the reveal, and the disclosure of causal and inferential structure

**Standalone research brief and investigation plan**  
Louis Maddox · originating discussions, 28–29 December 2026  
Status: a research conjecture and a proposed experimental programme, not an established theory or a completed empirical study.

---

## 1. What this project is, and why it matters

This project begins with a problem of writing about software but does not remain a project about software documentation. It is an inquiry into why certain explanations possess extraordinary intellectual and dramatic force, why superficially similar explanations seem empty, and whether the distinction can be made precise enough to study and eventually to use in the production of better writing.

The working expression is **manifest density**. It is deliberately not yet a formal metric. It names Louis's sense that a nature documentary can be a powerful work of storytelling for something like the reason that the reveal in detective fiction is powerful: a great deal of previously encountered material becomes intelligible through a mechanism. It is not simply that the documentary supplies many facts. At a particular moment, what appeared to be a collection of independent observations begins to hang together. The viewer understands an animal's behaviour, its relations to other organisms, and sometimes an ecosystem-scale phenomenon, through biochemical, physiological, behavioural, developmental and evolutionary mechanisms.

The initial intuition is that much of the weight of such a reveal comes from the density of substantive connections which the exposition makes available to its audience. Logical density, in this sense, is not stylistic density, technical vocabulary, brevity, graph degree, or the number of observations. The important connections may include implication, evidence, constraints, causal production, mechanistic organisation, historical explanation, and the consequences of counterfactual changes. Different sorts of relations cannot be collapsed into a generic "connected to".

There are two closely related ambitions, and they should remain distinguishable:

1. **A descriptive and critical inquiry into discourse.** What is the relationship between the structure of an exposition, the causal and logical structure of what it presents, and the experience of a revelation or recognition? Can we recover that relationship in concrete literary, scientific and technical examples? Can we account for the difference between an apparent and a warranted reveal?
2. **A constructive inquiry into writing and programming.** Can we acquire and manipulate the underlying explanatory structure independently of prose, then arrange its disclosure in prose, diagrams or animation? Can the process preserve authorial judgement and produce explanations that support independent reasoning, rather than more fluent summaries?

The intellectual home proposed for the first inquiry is [Reed](https://reed.spin.systems), in continuity with Louis's existing series [Beyond the Tree](https://reed.spin.systems/beyond-the-tree) on the Enhanced Rhetorical Structure Theory (eRST) paper. Louis clarified that Reed is for engaging with written works, not an arbitrary personal notebook. The project therefore belongs there *as an actual engagement with eRST and the literature of discourse and explanation*, using the three corpora below as a comparative investigation. A later practical account of an implementation or software-writing method could belong on [Cog](https://cog.spin.systems). Do not turn this into a generic blog launch or relocate the existing sites.

The desired outcome is not a triumphant article announcing a new theory. It is a durable research project with its originating question intact, primary evidence available for scrutiny, competing accounts, annotated examples, controlled comparisons, and a candid account of what still cannot be established. It may yield a public essay, a technical annotation method, both, or a negative result.

## 2. Preserve the genesis of the idea

The chronology matters. The hypothesis arose through a particular frustration, a particular method of recovering intuition, and a later analogy. Do not replace this record with a retrospectively tidy origin story.

### 2.1 28 December, 09:15 UTC: the problem of bad prose

Louis was reading the Wend taxi tutorial and struggling to understand it. His initiating message was:

> I am trying to read the wend docs but the taxi tutorial is still written in a quite odd way… Cold start problem but for fixing slop prose you can’t parse but ostensibly describing a vibe coded library which in turn you didn’t check corresponds to your original exposition: now you have 2 problems
>
> I’ve a weird hunch that the only way to fix the problem of the wretched voiding of authorial voice in slop prose (part and parcel of its being unintelligible) is gonna be something like lifting/exporting to a non-prose format that’s easier to remould, and then lowering/reimporting
>
> I still feel that LLMs operate implicitly on the basis of everything being a summarisation task, and when writing prose, that vacuousness is a readout of the summarisation hitting the bottom of the barrel (finding a lack of anything to condense and just putting density in through default mannerisms)

There are at least two problems here: whether the source program corresponds to the explanation the author thinks he is giving, and whether the writing makes that program intelligible. A prose revision that takes the existing text as its specification can preserve false premises and make them read more fluently. The actual implementation has to be consulted independently. But merely checking the literal facts against code would not exhaust the problem: an entirely accurate list of facts about a mechanism may still be an unsatisfying explanation.

Louis's proposed lifting/lowering process arose as a way around the problem. Lift the account out of the prose, into a representation in which its structure can be inspected, tested and remoulded. Lower it back into language or another medium only after dealing with the underlying account. Preserve what the writer finds worth attending to while doing so. This last requirement is critical: authorial voice must not be reduced to sentence rhythm, favourite words, or the addition of stylistic eccentricities after the content has already been determined.

The observation about LLMs operating as if everything were a summarisation task is an origin hypothesis about a perceived failure mode, not an established claim about all models. The distinctive danger it identifies is that a model may introduce linguistic cues to structure where it has no substantive structure to reveal. Such writing can look dense while leaving the reader unable to make sense of why one thing follows another.

### 2.2 28 December, 09:16 onwards: translational work rather than polishing

Louis recalled the process of making the mibz2 explanatory film. Turning prose into a video did not automatically make it easy to understand, but it enabled him to grapple with a geometric intuition and consult the actual implementation. He then had to sit with the individual parts and struggle to re-verbalise them. The social posts emerged out of that work.

The exchange about Wend distinguished two kinds of geometry. In mibz2, one might follow positions, walks, return words and data moving through a computation. In Wend, the relevant geometry may instead concern possible path bindings, overlapping namespaces, the order of runs, and the temporal history of file production. There is no reason to assume that one visual grammar suits both. Diagrams should ideally make discrepancies between legitimate interpretations visible rather than merely illustrating a paragraph.

Louis later pushed the proposal to a limit: disallow text in the diagram layer, requiring the human writer to express their understanding of the nonverbal picture (he compared this to charades); then re-verbalise the account if the understanding really corresponds to the semantics. He asked whether this was related to Deleuze's notion of overcoding, while the exchange distinguished transcoding between modalities from an authorial order being imposed on them. Preserve these as intellectual antecedents without making the new study contingent on the correctness of any specific Deleuzian interpretation.

At 10:43 UTC he described the importance of strong guards on motivated language: an abstract description of a program routine must not attach an apparent motive or consequence to a representation choice when that relation is not justified. At 10:56 he explicitly distinguished the new project from the already-existing proofs and cost models. It concerns an intuition-building expository annotation layer over the program, not auto-generated docstrings.

### 2.3 28 December, 11:50: an independent experimental clue

Louis shared the outcome of a first-return-word laboratory developed around mibz2. It investigated three substantially different representations:

- checked derivations which compose understandings only through justified inferences;
- competing predictions which identify examples capable of discriminating between plausible misunderstandings;
- reversible edits to the underlying account which can regenerate prose, diagrams and animation while preserving authored wording.

The pivotal finding was that one could test an expository connection by determining whether the information conveyed by a unit was sufficient for the next question. One of the laboratory's smallest examples involved two shortcuts through an inverse BWT representation which emit identical bytes but land at different rows. A first wordless animation's 14 frames were identical for the two cases. Alternative positioning distinguished them. The report stated that 19 tests passed, and Rust and independent calculations agreed on 2,572 cases and 8,186 retained entries. These are reported computational validations, not evidence that the revised visualisation improves human comprehension.

That distinction is foundational for the present project. An image need not depict the wrong thing to be deficient. It may faithfully represent one property, such as emitted bytes, while suppressing a second property which the next explanatory step requires, such as destination row. The missing relation is not simply missing detail. The representation has collapsed a distinction that matters to an inference.

The existing lab and the separate effort to reconstruct the complete social-drafting language game should be consulted rather than duplicated. The present project's distinctive concern is the relation of rhetorical structure to independently warranted inferential and causal structure over the time of a reading or viewing.

### 2.4 29 December, 21:48: the documentary analogy

Louis returned to an unwritten thought from the preceding day:

> Dawned on me yesterday that the spectacle of biology (e.g. nature docus) is a lot like that of the ‘reveal’ in detective fiction, its dramatic weight comes from building up an immense logical density, an explanation of social behaviour at ecosystem scale via biochemical mechanism
>
> (For obvious reasons this felt relatable to motivating a desire for some sufficiently dense logical system of reasoning about code)
>
> …unfortunately I can’t really recall what logical density I was considering when I had this thought

Recovering the 09:15 and 11:50 exchanges helped reconnect the thought to the original critique of writing. Later, at 22:19, Louis named the quality that the Wend tutorial seemed to lack as “manifest density”. At 22:23–22:27 the discussion turned from an acknowledgement that density might be positive to how the idea could be investigated. Louis proposed eRST, then proposed comparing three corpora: *Blue Planet III*, the poorly written Wend taxi tutorial, and the social-drafting record.

Louis insisted that the relevant connection is not merely network connectivity but causation, including biochemical mechanisms and evolved behaviours. He finally distinguished the eRST linkage in the prose from the logical connections underneath it. This correction governs the project: an annotated rhetorical graph is not the underlying account of the world.

**Do not lose that distinction by reducing the new project to graph analysis of writing.** Nor should the evolutionary/biochemical motivation become a decorative analogy for existing software work. The nature documentary should be a primary object of analysis in its own right.

## 3. Develop the idea: what "manifest density" might mean

### 3.1 Facts, relations, and the difference between appearing dense and being dense

Imagine that an explanation contains observations A, B and C. A happens before B. B looks surprising given C. A further statement D is eventually supplied. There are several possibilities:

- D is an additional interesting fact about the same topic, but it does not constrain A, B or C.
- D restates A, B and C at a more abstract level. It appears to unify them by naming a category.
- D invokes a mechanism M whose operations produce A and B under certain conditions, and explains why C ceases to be surprising.
- D offers M as an apparently satisfactory story, while the evidence cannot in fact distinguish it from another mechanism M'.

The second and fourth can sound highly explanatory. Only a properly warranted version of the third adds the relevant underlying inferential structure. Furthermore, a reader who has genuinely understood M may be able to derive a consequence E which the writer has not explicitly stated. That ability is an important candidate indicator of what we mean by intelligibility.

This suggests three separable qualities:

| Quality | Description | What might fail |
|---|---|---|
| Latent structural richness | The number and character of substantive dependencies in the world, mechanism or program under consideration | The object may not contain the purported mechanism, or the causal account may be unsupported. |
| Rhetorical organisation | The textual, visual and narrative relations by which an exposition presents its material | A description may be disordered, under-motivated, overly local, or full of false cues to explanatory relations. |
| Manifest inferential structure | The substantive relations an audience can recover from the exposition, including what they allow it to reason about independently | A technically dense text can fail to make a relation discoverable; a persuasive reveal can make an unsupported relation feel obvious. |

"Manifest" is therefore essential. A mathematical proof, algorithm or ecosystem may be rich with relations independently of the exposition. The writer cannot be credited with making every relation present in the world manifest simply because the exposition mentions that world. Equally, a short passage or a wordless sequence might reveal a great deal without enumerating many propositions.

Do not treat this table as a settled ontology or a quantitative definition of density. It is the first operational distinction to test.

### 3.2 The reveal and the reversal of direction

In a detective story, clues are often encountered before the audience has the mechanism that makes them jointly intelligible. The reveal can produce a retrospective reorganisation: a previously isolated detail becomes evidence for a particular hypothesis; another detail that was apparently irrelevant becomes discriminating; something that seemed contradictory now follows from an unstated condition.

Two directions of reasoning must remain distinct.

- **In the world of the story**, the mechanism or sequence of events produces the traces.
- **In the detective's reasoning**, the traces license, constrain or suggest the reconstruction of the mechanism.

The second direction is often abductive (inference to a candidate explanation), rather than deductive. Multiple hypotheses may be compatible with the same traces. The audience's feeling that the story has closed is no guarantee that the explanation is uniquely entailed. A detective author can stipulate the fictional world and arrange its evidence so the resolution is satisfying; an account of nature or software must answer to something outside the exposition.

This supplies a particularly productive question for the study: *does the apparent reveal change the reader's understanding of what the earlier facts count as evidence for, and can the reader now reason in the other direction to predict a consequence of the mechanism?*

The account should preserve time. A final discourse graph flattens the order in which a reader learned things. The phenomenon under investigation can only be recovered by asking what the reader has seen at each point, which relations were then reasonably available, which relations had to await a later explanation, and what earlier material that explanation reorganises. One can produce an extremely broad graph yet disclose everything at the outset, or a rather small graph whose relations are withheld and then made salient at the right moment. These are not interchangeable.

### 3.3 Biology: why biochemical and evolutionary explanation are not merely "more connections"

The documentary is not just a convenient demonstration of narrative form. Louis's particular intuition concerns explanations that connect widely different scales. A chemical or physical process within an organism may give it a particular range of possible behaviours. An individual's actions may interact with others' actions to produce group-level dynamics. The availability of resources or the structure of an environment can alter which behaviours are successful. Over generations, selection, inheritance, development, population history and other evolutionary processes help account for why certain capacities or dispositions are present.

A rigorous account must distinguish these explanatory questions. Tinbergen's four questions are directly relevant: mechanisms of behaviour, its development (ontogeny), its function or consequences for survival/reproduction, and its phylogenetic history. In particular:

- A molecular or physiological mechanism does not automatically explain why it evolved.
- The fact that a behaviour has a useful consequence does not, by itself, establish its evolutionary origin or adaptive function.
- A physiological cause for one individual's behaviour does not automatically establish how the interactions of many individuals generate an ecosystem-scale outcome.
- Historical/evolutionary explanations and current mechanisms can meet at the same phenomenon without being interchangeable.
- It may be necessary to explain context, environment, inter-individual organisation and changing feedback, rather than to assert a single unbroken reduction from molecules to the ecosystem.

The proposed research must therefore be sensitive to the *kind* of causal explanation, its scope, the organisation of entities and activities, and the evidence for cross-scale bridges. A mechanism that has merely been named, or the use of evolutionary vocabulary without a well-supported account, cannot count as a demonstrated reveal.

A biologically compelling sequence might show a behaviour the audience does not initially understand, disclose the physiological capacity that enables it, explain how environmental conditions call that capacity into use and how interactions among organisms follow, and then introduce the evolutionary question of how the capacity came to exist. This is a hypothetical description of an explanatory pattern, **not a claim that a particular Blue Planet III sequence contains it**. The actual episodes have not yet been annotated. We should be able to find cases which support the conjecture, cases which complicate it, and cases in which drama arises from entirely different sources.

The original intuition was the weight of this convergence: not the addition of disconnected scales and facts, but an account in which observations at different scales become mutually intelligible without confusing their different conditions of explanation.

### 3.4 Software: the structure below the prose is not just the program text

A similar distinction exists in software. A program has semantics and possible behaviours. It also has mathematical invariants, representation choices, resource costs, implementation constraints and the history of alternatives considered and rejected.

Understanding a code fragment may involve several legitimate relations: an invariant entails a property of an output; the ordering of two operations prevents one from observing incomplete data; a choice to pack table entries changes their footprint and therefore may affect cache residency; a proof establishes equivalence between two algorithmic forms under particular preconditions; a benchmark permits a scoped empirical claim, not a universal causal explanation.

These connections differ in their warrants. A Lean theorem is not a microarchitectural measurement. A Cachegrind count is not observed wall time. A design motive is not necessarily a consequence of the design. A correct execution trace is not a universal proof of correctness. A rejected historical design can explain why a current routine takes its form without that motive being forced uniquely by the algorithm.

This distinction between semantics, program refinement, performance interface and measured hardware costs is already important in Louis's other research. The new project does not replace any of those layers. It asks which relations among them an exposition makes understandable, when, with what evidence, and whether they prepare the reader for subsequent reasoning.

The film/social drafting record offers an actual example of why this matters. A table entry being packed into 32 bits and a single hop traversing an entire word are both meaningful facts about the implementation. But one cannot simply join them with "so" if the packed layout was chosen for cache residency and the traversal property would persist with separate arrays. An accurate paraphrase of each fact can still form an inaccurate explanatory relation. This is the distinction between causation, enabling condition, design motivation and juxtaposition. The issue was exposed through the human's scrutiny of the proposed wording, not by a generic request to make the prose more fluent.

### 3.5 The role of authorial voice

The writer's distinctive judgement is exercised partly in choosing what to attend to, and which distinctions the audience should acquire in what order.

If two examples initially appear identical, the author may choose to put them next to one another, hold the relevant distinction back for a little while, reveal a representation that makes the difference perceptible, and then let the reader use that distinction on a new example. A pause, a sparse diagram or a deliberate omission can be important because it gives the reader a chance to reason. Conversely, an LLM may try to fill every such space with prose that gives the impression of explanation.

This is not equivalent to maximising the number of accurately described relations per sentence. A reader can be overwhelmed by a genuinely elaborate mechanism. There is intellectual substance in deciding which conditions can be assumed, which relations must be made visible first, and how to introduce an example which discriminates between two readings. These decisions are also audience-dependent. The underlying mechanism is not audience-relative in the same way as its disclosure.

The lifting/lowering proposal might be valuable precisely if it leaves these decisions available to the author, while making independently checkable explanatory relations available for inspection. The representation is not intended to mechanise taste. It is intended to make the substantive work of authorial judgement possible without having to reverse-engineer a paragraph of vacuous prose first.

## 4. The role and limits of eRST

The point of bringing the enquiry to Reed is that there is a specific written work to engage with, not merely a convenient set of terms. Louis's existing [Beyond the Tree](https://reed.spin.systems/beyond-the-tree) introduces the fragmentation problem in discourse parsing, eRST's formal machinery, and its associated resources. The next research essay would be a substantive continuation and critical application of that paper.

Read Zeldes et al., [*eRST: A Signaled Graph Theory of Discourse Relations and Organization*](https://aclanthology.org/2025.cl-1.3/) (Computational Linguistics, 2025), alongside the [project site](https://gucorpling.org/erst/) and [annotation guidance](https://www.gucorpling.org/en/gum/rst). The [GUM corpus representations](https://github.com/amir-zeldes/gum/blob/master/rst/README.md) provide examples of actual annotations and export formats.

Classical RST accounts for the relation of elementary discourse units and larger spans through a hierarchical labelled structure, including the distinction between nuclei and satellites. This can capture the rhetorical organisation of an explanation well, but a primary tree cannot always express multiple relations an observation bears to other spans of a document. The eRST proposal enriches this structure with certain secondary relations that can reach across the tree, concurrent and non-projective relations, and annotated signals of discourse relations, including connectives and other lexical, syntactic or semantic features.

The research opportunity is not simply to render a prettier discourse graph. The specific advantages are:

1. **Segmentation and scope.** We can identify the actual pieces of discourse and the spans a relation connects. This prevents a loose claim that "the next paragraph explains the last" when the link might reach far earlier or have narrower scope.
2. **Typed relations, rather than unlabelled adjacency.** Evidence, causal/resultative relations, contrast, concession, elaboration, purpose, background and other relations can be distinguished according to the actual relation inventory and guidelines. A specific relation warrants a specific interpretive claim.
3. **Primary organisation versus concurrent relations.** The principal narrative purpose of a unit can coexist with another signalled relation to earlier material. A reveal may be particularly interesting because it does not fit into the single primary organisation. But this is a hypothesis: do not presume that all of its relations need or qualify as eRST secondary edges.
4. **Signals.** eRST annotations can identify which textual material indicates a relation. The writer's use of "so", "because", reference, repetition or syntactic construction can be examined independently of whether the claimed dependency holds in the world.
5. **A reproducible comparison across examples.** We can compare a produced text, a flawed text, and successive revisions using a common vocabulary. Rather than asserting that one is better, we can identify what actually changed in its relational structure.

There is a crucial limit to be respected. The eRST paper constrains secondary edges and explains which signals it uses to introduce them. It is not an instruction to annotate arbitrary relations the analyst wishes were present. When eRST cannot represent a relation of interest, preserve that as a finding and add a separate research layer, with its own annotation rules. Do not quietly redefine eRST to fit the thesis.

More fundamentally, the eRST graph describes an organised discourse, not the complete causal or logical structure of what the discourse presents. A rhetorical relation of cause can faithfully annotate the fact that the passage *presents* an explanation even if that explanation is mistaken. A scientifically warranted causal dependency might exist without having been expressed or signalled in the prose.

Therefore eRST supplies one graph of the inquiry. It does not provide the other graph. And the manifest quality lives in the relationship between them, not in the edges of either graph alone.

## 5. The proposed analytical objects

We can state the initial project as a two-graph analysis, with a correspondence between them and a time-indexed account of disclosure. The graph vocabulary is provisional. We should keep the possibility that hypergraphs, proof objects, event structures, relational tables or other representations are better suited to particular domains.

### 5.1 D: the discourse graph

D is an eRST representation of the actual linguistic discourse. It contains:

- discourse units, their ordering and larger spans;
- the primary tree and its nuclearity/relations;
- secondary relations only where the eRST specification warrants them;
- the exact spans and signal annotations;
- the provenance of the text, its revision or timestamp, annotator, and confidence/disagreements.

For documentary material, time-aligned visual events form an additional layer alongside D. A shot, a zoom, a scene transition or a visual recurrence can be evidential or explanatory for a viewer, but the standard eRST graph should not falsely treat those events as ordinary textual EDUs. Define a separate multimodal extension if justified by the findings. Describe music or sound only as non-reproducing observations of dramatic context; audio is not needed to replicate the work.

For the social dialogue, retain speaker, turn and revision identifiers, and analyse the discourse both locally across turns and separately for each candidate prose passage. A graph of the entire dialogue is not automatically a graph of the final prose.

### 5.2 U: the underlying structure

U is an independently grounded representation of the substantive phenomena. It contains propositions, entities, events, mechanisms, relations, conditions, witnesses and evidence. It is not a graph extracted by trusting the rhetorical transitions in D.

Suggested initial relation classes (to be revised empirically):

| Class | Example of what it represents | Typical warrant |
|---|---|---|
| Logical entailment | Invariant and precondition jointly imply an output property | Proof, explicit derivation, checked finite model where scope permits |
| Evidential support | An observation discriminates between alternative mechanisms | Experiment, observation, source study, or an explicit contrast |
| Causal production | A process changes a state or creates a consequence | Established mechanism, intervention or carefully qualified observational evidence |
| Mechanistic organisation | Entities and activities jointly produce a capacity | Scientific account, state transitions, executable specification |
| Historical/phylogenetic dependence | A trait or design is understood in light of its history | Comparative or historical evidence; not a teleological assumption |
| Functional constraint | A task requires data to be available before use | Program contract, execution dependency, resource or environmental constraint |
| Enabling condition | A capability makes a behaviour possible in particular circumstances | Necessary/sufficient conditions stated and tested where feasible |
| Design motive | A representation was chosen to achieve a specific goal | Design journal, author testimony, code alternatives, measurement |
| Counterfactual/alternative | A specified change would result in a different outcome under stated assumptions | Intervention, proof, execution, or calibrated model |
| Descriptive/co-occurrence | Two things are observed together without claiming cause | Source observation, explicitly distinguished from causal relations |

These are not claimed to be existing eRST labels. They concern the interpreted world or program. A relation may require several premises jointly, so do not automatically break every relation into pairwise arrows. Use a hyperedge or explicit inference node for conjunctive premises, necessary versus sufficient conditions, and alternative hypotheses. Some phenomena exhibit feedback across time; a static acyclic graph may be inappropriate unless time is modelled explicitly.

For the biological corpus, separate the claims that the documentary itself makes from relations independently supported by relevant scientific sources. If a biochemical explanation is absent from the programme, do not add it to the viewers' information just because the researcher finds a scientific paper. Keep the missing explanatory link visible. If evidence is weak, mark it as such rather than compelling a complete graph.

For the software corpus, independently inspect source, proof scope, tests and design decisions. The code and its semantics—not another generated summary—are the authoritative starting point. A particular observation may establish less than a universal theorem. Preserve that scope.

### 5.3 M: the correspondence between discourse and underlying structure

Map elements of D and multimodal events to the claims, evidence and dependencies of U. A map can be many-to-many, partial or ambiguous.

For each asserted or suggested relation, record whether the correspondence is:

- directly and independently warranted;
- warranted only subject to explicit assumptions or a narrower domain;
- plausibly suggested but not independently established;
- contradicted by evidence;
- a discourse-organising relation rather than a claim about U;
- missing from the exposition despite being relevant to a later inference;
- indeterminate, requiring further analysis or specialist input.

The final two categories matter greatly. We do not want a system that calls every unexpressed consequence a defect, much less every grammatical connective a lie. A relation becomes explanatorily important relative to a particular question, a particular audience, a downstream inferential demand and the writer's chosen aim.

This correspondence is also where "therefore" can be scrutinised: D can correctly identify a Result-like or inferential rhetorical relation, but U may show that the adjacent facts are merely compatible or co-occur. Conversely U can justify that one operation enables another, while D offers only two successive descriptions and never makes the relation discoverable.

### 5.4 K(t): disclosure over time

Treat the reading/viewing as a sequence of moments t: an EDU boundary, a shot boundary, a dialogue turn, or a meaningful revision boundary. Define an explicit audience profile and its prior knowledge. At each moment, record:

- the information the audience has actually received;
- the hypotheses compatible with the observations so far;
- which relations are explicitly stated, which can reasonably be inferred, and which remain unavailable because a premise or a distinguishing observation has not been supplied;
- new questions now answerable and their warranted answers;
- earlier observations whose explanatory relevance changes at that point.

K(t) is not a claim that every actual reader possesses all logically deducible knowledge. It is a model of available evidence and permitted inferential opportunities. Human understanding requires separate observation or testing. This prevents an executable graph reachability calculation from being passed off as psychology.

A candidate operational account of a reveal is a change in K(t) in which a relatively small disclosure establishes or materially constrains a mechanism and thereby makes several previously available observations explicable or several fresh queries answerable. It may reduce the number of viable interpretations, or change the relevant warrant connecting them. The direction could be retrospective, causal (forward prediction), counterfactual, or cross-scale. A reveal can also add uncertainty by undermining a previously plausible explanation.

Do not force one definition. Compare at least three candidates:

- **Retrospective relational reorganisation:** previously presented observations acquire a new shared explanatory relation.
- **Discrimination:** a new observation distinguishes competing interpretations which the previous evidence could not separate.
- **Predictive/transfer gain:** the audience can now answer previously unanswerable questions about new cases or interventions.

A passage may succeed in one respect and not another. It might appear to resolve everything yet permit no correct novel inference. That is an especially valuable negative case.

## 6. The primary comparative corpus

The three objects proposed by Louis are not just one good prose example and one bad prose example with a bonus. They have different functions in the research design. The study must not flatten them into a single ranking.

### A. Blue Planet III: completed explanatory spectacle

Official series sources: [BBC Earth](https://www.bbcearth.com/shows/blue-planet-iii) and [BBC Player](https://player.bbc.com/en/brand/blue-planet-iii). The series comprises six episodes covering tropical seas, open ocean, seasonal seas, polar waters, deep ocean, and a final forward-looking episode. Confirm actual episode titles, edits, running times and authorised availability before pinning a corpus. Do not infer any particular biological mechanism or rhetorical arc from programme descriptions or trailers.

The analysis should begin from Louis's actual observation of the documentary as a dramatic artifact. Ask him, if he recalls it later, which scene originally generated the thought, but do not let that missing recollection halt the work. Use a small initial set of accessibly viewable sequences spanning different explanatory modes. Later annotate at least one full episode or a predeclared set of sequences from all six if authorised access allows. Retain an inventory of considered, selected and excluded sequences, with explicit reasons, so the sample is not composed entirely of cases that fit the thesis.

Candidate selection strata:

- A behaviour presented as puzzling before an explanatory disclosure.
- A sequence in which an explanation moves across organismal or molecular and social/ecological scales.
- A sequence explicitly concerned with evolution, inheritance, adaptation or historical change.
- A suspenseful chase, survival sequence, or other compelling visual narrative with little causal explanation, as a contrast.
- A fact-rich exposition without dramatic withholding or retrospective reorganisation.
- A scene which feels conclusive but where its explanatory claims require scientific qualifications or cannot be verified with the available evidence.

These are proposed categories, not preclassified scenes. Use actual programme observations to determine whether they exist. If the series mainly uses proximate behavioural or ecological explanations rather than explicit biochemical mechanisms, that is substantive evidence about the initial claim; do not invent connections to fill the missing level.

Construct a timecoded inventory of narration units, shot descriptions, depicted behaviour, visual and temporal evidence, on-screen text, and any explicit claims. Preserve separate narrative and scientific chronologies. A shot may be filmed at a different time or scene edited into a sequence; visual juxtaposition does not establish causal sequence.

Access and rights: view the programme through lawful authorised access or use transcript/notes supplied by Louis. Store permitted text and notes privately; do not redistribute full subtitles, screen recordings, footage, score or long copyrighted transcripts. Public artifacts should contain original annotation, short appropriately attributed excerpts if permissible, descriptions, timecodes, sources and synthetic diagrams. Do not use protected musical passages in any generated artifact. If access is missing, report that limitation and proceed on the remaining corpora without fabricating a transcript.

For each chosen sequence, construct U from independent scientific evidence, not a paraphrase of the programme. Start with its actual shown or narrated claims, identify sources by species, context and finding, and distinguish direct observations, well-established mechanisms, conjectures about adaptive function, and speculative evolutionary explanations. Source researchers should independently check factual identity, not infer a causal relation merely from the drama of the scene.

Output: a comparative timeline of what is shown, what is said, what is evidenced, when a mechanism is disclosed, which earlier details it makes relevant, which alternative accounts are ruled out or remain, and what a viewer could ask next. Include unjustified or incomplete reveals, if found.

### B. Wend taxi tutorial: allegedly poor exposition of a rich mechanism

Primary object: the particular version of [the public taxi dataset tutorial](https://lmmx.github.io/wend/tutorial/taxi-dataset/) that prompted Louis's 28 December complaint. The likely repository path is `docs/site/tutorial/taxi-dataset.md` in [lmmx/wend](https://github.com/lmmx/wend); verify the exact revision and published contents from that date. More recent edits may have changed it. Pin the original version, the corrected version if relevant, and the exact implementation/release to which each refers. Do not substitute a newer tutorial and then claim to have recovered the original frustration. The already-written taxi example and later history research are distinct sources.

Important existing evidence: the problem of distinguishing the publication month of a source file from the pickup month of its trips. A February source can include a January pickup. An algorithm that compacts January too early may miss a later contribution; one that writes all contributions to the same fixed output file can overwrite an earlier contribution. A reader who does not yet understand these distinct mechanisms can be confronted with an apparently arbitrary table of three strategies and numerical results. The missing explanatory order may be more important than the length or vocabulary of the passage.

Independently reconstruct the actual example, its source rows, path template variables, file naming, ordering assumptions, operations, possible collisions, dependency conditions, and what the shipped Wend API really establishes. Produce traces for the distinct incorrect and correct strategies. Establish which claims are about paths as declared, which are about observed execution, and which are not guarantees of arbitrary user Python code. Where the tutorial's examples rely on a given Wend version, use that version.

A particularly illuminating related example exists in the separate unreleased history work, [PR #185](https://github.com/lmmx/wend/pull/185). Its [pinned fixture](https://github.com/lmmx/wend/blob/6bea4c2/examples/rerun_taxi.py) and [guide](https://github.com/lmmx/wend/blob/6bea4c2/docs/site/guides/reruns.md) are verified starting points for a *controlled transfer test*, not substitutes for the original tutorial.

**Worked example: the same directory, two different situations**

January's source contains three January trips. The first February source contains one January trip and two February trips. Splitting by pickup month yields January part files named from-01.csv and from-02.csv. At that point both belong.

Now the February source is corrected: its January trip was a mistake. The rerun writes its February part, but does not name a January part. The old January from-02.csv is still present. The January directory has exactly the same two filenames as before. The old procedure sees no path collision or invalid tree, yet reading both files counts four January trips where only three belong.

The reveal is not the identification of another filename. It is the distinction between *a valid-looking file path* and *a file that belongs to the completed output set of the current expected run*. That distinction makes the original apparently valid directory listing newly intelligible.

The history prototype declares the run key and its open (data-dependent) variables. At the run's boundary, it can report a leftover named within that run's output family but not declared among its outputs, rather than deleting blindly. It can require an explicit cleanup, a successful run, and evidence from the last expected runs before gathering the complete output set. This work is unreleased in the cited branch, so explain it as such.

Now ask the reader a fresh question without supplying the answer immediately:

> Suppose the obsolete file is absent, but the most recent February split crashed. The directory looks clean. May the monthly join proceed?

Under the proposed history semantics, a clean directory alone is not enough; gathering requires the expected latest runs to have completed successfully. The guide explicitly demonstrates refusal after a run aborts. A reader who derives this understands the completeness distinction rather than merely remembering the rule "delete stale files".

This is a candidate demonstration of the hypothesised mechanism of explanation. It also distinguishes the *world graph* (which files the run produced and whether it completed) from the *discourse graph* (how a writer arranges the examples, contrasts and explanations). The visual scene can be identical while the warranted conclusion changes. It resembles the first-return animation that emitted the same bytes but ended at different rows.

An honest analysis of the original bad tutorial could find weak rhetorical organisation, false claims, insufficient context, inadequate distinguishability or simply a mismatch between author and audience. Do not assume which deficiency dominates before running the comparison.

Output: eRST annotation of pinned original prose and an independently reconstructed U, an evidence-linked account of omitted or spurious relations, concrete distinguishing examples, and an experimental alternative explanation (not an edit to public documentation).

### C. The mibz2 social drafting record: the process of producing intelligibility

Primary record: [SOCIAL-DRAFTING.md, cd9d5c51](https://github.com/lmmx/mibz2/blob/cd9d5c51fcde14a1a34f096ae3f1b96729369d67/research/explainer-film/SOCIAL-DRAFTING.md), with 146 messages, 73 by each speaker, original punctuation, wording, numbered messages and links preserved according to the extraction report. The original share is [here](https://chatgpt.com/share/6b323228-cb04-83ed-b30e-87899c2c67f8). Use the pinned repository file as the canonical study material; preserve it unchanged. Also examine the actual film, the code and any available final social posts for the corresponding passages, checking versions rather than assuming the transcript is an exact record of what was posted.

This corpus is uniquely useful because it records the formation of an explanation. The two other corpora give a published artifact. Here one can follow a draft becoming unsatisfactory, a human identifying an issue, the assistant attempting a repair, a rereading of the code or journal, a modified representation, and a re-verbalisation.

The task is not to reduce the conversation to the instruction "ground in code". Louis has already requested a broader inductive study of the *whole* language game, including the full move set, questions, objections, editorial choices, proposed wording and revisions, with held-out testing. That work should remain distinct. Use it as a source of candidate explanatory interventions, not as a pre-labelled truth against which every passage is forcibly classified.

Investigate:

- Which propositions and rhetorical relations are present in each draft?
- Which underlying distinctions or mechanisms were already known but not expressed?
- Which authorial interventions make missing relations explicit, and which correct inaccurate or unmotivated relations?
- Which ones improve the audience's conceptual readiness for the next explanatory unit rather than simply adding detail?
- When does a revision remove a previously valid relation through overcompression?
- When does additional prose fail to add inferential substance?
- Which effects are caused by new visits to code or design history, and which are due to rearranging the already available account?
- What is the relation between the author's own articulation of an intuition and changes in D or M?

High-value worked contrast: the exchange around messages 050–060 in the pinned transcript, concerning compact table entries and whole-word hops. Retrieve the exact successive phrasings and the code, rather than relying on a recollection of who introduced a connective. A prior read established that a compressed formulation with "so" appeared during the exchange, but did not determine who authored that addition. The human's unambiguous objection was to the missing account of the reason for packing. Analyse whether the relation suggests causation, motivation, enablement or mere juxtaposition, then check the dependency using the implementation and design history. Preserve uncertainty and the exact attribution of each edit.

Other useful contrasts include moments where the diagram's chosen depiction was mistaken for an algorithmic constraint, moments of overcompression followed by re-grounding, and moments where changing a phrase changed what question a reader could answer. Do not impose these as the only relevant cases; annotate a development subset independently and test on reserved messages, including cases which the initial account does not anticipate.

Output: linked successive discourse graphs and underlying-account revisions, with evidence of what the author's intervention actually achieved. Distinguish a changed phrase, a new rhetorical relation, a newly grounded claim, an altered interpretation, and a novel inference. They are different types of progress.

## 7. What to investigate and how to falsify it

The working conjectures are deliberately separated. They need not all succeed. Agree the exact sampling, segmentation and annotation rules before inspecting held-out sequences. If measures are proposed after seeing the data, label them exploratory and test them on fresh material.

| Hypothesis | What would support it | What would count against it |
|---|---|---|
| H1: a reveal discloses substantive relations between previously encountered observations | A small disclosure links diverse earlier observations through a warranted mechanism; the viewer can answer a fresh question | Comparable dramatic climaxes involve no such gain, or the putative links were already fully available |
| H2: logical/causal grounding is distinct from rhetorical graph density | Texts with similar eRST graphs have sharply differing warrants or transfer success | Rhetorical organisation explains the differences without needing a separate underlying-account layer in the tested cases |
| H3: the original Wend difficulty arises in part from unavailable inferential links | Reconstruction reveals missing distinctions that are prerequisites to understanding later claims; adding them improves understanding | The issue is merely terminology, reader expertise, accidental defects, or no improvement on independent tasks after repair |
| H4: social-drafting revisions add or repair substantive connections, not merely wording | Authorial interventions alter M or K(t) in traceable ways and yield independently warranted answers | Revisions are chiefly stylistic or no reliable mapping between interventions and inferential gains emerges |
| H5: cross-scale causal convergence can contribute to a documentary's dramatic force | Annotated sequences disclose genuinely supported bridges between levels, and viewers report or demonstrate changed understanding | Strong drama unrelated to explanatory density, or the relevant bridges are absent from the sequence/unsupported by scientific sources |
| H6: lifting and lowering may preserve authorial judgement while improving exposition | An alternate representation sustains faithful claims, supports new questions and permits revisions without generic stylistic smoothing | A prose-only approach performs as well or better, the representation discards key distinctions, or projections erase important authorial choices |

Do not treat a single example as confirmation of all hypotheses. The documentary, tutorial and conversation are a purposively selected comparative corpus. They cannot establish population-level laws of discourse without larger, appropriately sampled studies. A thorough qualitative explanation with clearly described disconfirming cases is a useful first result.

### 7.1 Phase 0: preservation, consent and source pinning

Create a corpus manifest preserving the original discussion and chronology, all source links, precise versions, date/time and access terms. Include the dated originating messages and the distinction between Louis's words, the interlocutor's interpretations and new hypotheses. The public project need not publish private chat excerpts. Request approval if later sharing them beyond motifs already made public.

Record documentary episode identities and the lawful means by which the researcher viewed them. For every software example, pin code and documentation separately. Freeze the already-authored social conversation. Record availability gaps. Obtain the eRST paper and guidelines from the primary sources; establish what is standard eRST and what belongs to the new project.

No need to wait for all episodes to be accessible. A small verified documentary passage, the Wend material and a segment of the social dialogue suffice for an initial methodological pilot. Never mark the entire series analysed until it is actually analysed.

### 7.2 Phase 1: pilot annotation

Choose one short scene from the documentary (if available), one explanatory passage of the original taxi tutorial, and one substantive sequence in the social transcript. Establish comparable units of analysis: a scene or causal narrative arc; a tutorial explanatory unit and its worked example; a linked sequence of drafts and objections.

Independently annotate D using the published eRST guidelines. Preserve elementary and composite discourse units, nuclearity, relation names, exact spans, signals and secondary edges. Record hard annotation choices. For film, attach time-aligned independently described visual units. For dialogue, track speaker and revision boundaries. Do not annotate a fictional text that the programme did not say, and do not silently absorb the analyst's interpretation into the transcript.

Independently build a minimal U adequate for the questions under examination, using sources or implementation without importing D's explanatory claims as axioms. Explicitly distinguish source-level assertions from analyst derivation. Build M and identify any unsupported, missing or contested correspondences.

For each sample, derive a few questions and establish their answers against U. Include at least one question distinguishing two plausible interpretations, one transfer question not answered verbatim and, where legitimate, one counterfactual question. Freeze the expected answers and scopes before asking participants or using automated reasoning. Include cases where the correct answer is "not enough information".

Run the pilot on all three examples before settling on one graph representation. If one domain requires a different scheme, preserve that and document why. The study should not spend months constructing infrastructure in the abstract.

### 7.3 Phase 2: independent reconstruction and temporal annotation

Expand each corpus using predeclared selection rules. For the documentary, include both reveal-like scenes and contrasts. For Wend, retain the original, an actual revision if available, and a deliberately constructed clarified representation. For social drafting, select development and held-out sessions/messages in advance, without contaminating the independent reconstruction with pre-existing labels.

For each sequence, reconstruct K(t), initially as human-annotated checkpoints rather than pretending to compute the entire closure of a viewer's beliefs. Checkpoint *before* and *after* a reveal or revision; also choose ordinary transitions as controls. Record multiple possible audience priors.

Useful descriptive questions:

- At which point does the relevant causal or inferential relation become recoverable?
- Is its disclosure signalled rhetorically, visually, both, or neither?
- Does it link relatively remote and previously separated material, or simply explain the previous sentence?
- Are several observations explained by a common mechanism genuinely, rather than by a shared label?
- Do the observations independently constrain the mechanism; does the evidence select one alternative rather than several?
- Are multiple explanatory scales linked, and what evidence warrants each bridge?
- Is the reader required to infer something that no earlier disclosure supports?
- What remains unresolved once an apparently satisfying explanation is complete?

An independent annotator should compare D annotations for units, relation/edge choices and signalling, then compare U independently for substantive claims and scope. Do not treat adjudicated agreement as the same as initial agreement. Report disagreements and reasons, not just an aggregate score. For a corpus too small for reliable statistics, use inspectable case analyses. Invite domain-specialist review where biological claims exceed the researcher's competence.

### 7.4 Phase 3: comparison and controlled perturbations

A comparison of finished examples alone is not enough. Construct controlled variants of brief *authorised or original* expository samples, changing one feature at a time where possible. Use the same underlying facts and the same target question. Possible variants:

1. A rich, warranted explanation in a sequence which prepares the reader.
2. The same underlying propositions in a deliberately disconnected order, withholding or omitting the bridge.
3. A fluent summary with explicit connective signals but no warrant for one or more consequential relations.
4. The legitimate inferential bridge restored, without adding unnecessary prose.
5. A different modality (e.g. wordless or minimally labelled diagram) that either preserves or suppresses the discriminating distinction.
6. A version that discloses the mechanism immediately rather than retrospectively, to separate dramatic timing from inferential completeness.

Avoid making the weak versions cartoonishly bad. Match length, vocabulary, sentence complexity and prior knowledge as much as feasible. An accurate direct explanation might be preferable to a dramatic reveal in a manual; distinguish the goals.

For Wend, reproduce the same-directory run distinction and crashed-run transfer case. For mibz2, reproduce the two equal-byte, different-destination cases under the appropriate pinned implementation. For the biological material, use original descriptions of verified mechanisms or schematic examples drawn from the evidence; do not manufacture biology, remix protected programme media, or reproduce its transcript.

Evaluate with independent questions: explanation of a novel observation, identification of a distinguishing condition, prediction of what follows under a change, recognition of insufficient evidence, and the ability to explain why a tempting but incorrect alternative is wrong. Literal recall should be included separately to distinguish memory for the exposition from understanding of the mechanism.

An agent or executable checker can test whether questions are *formally* answerable from an account, but cannot establish whether a person understood it. At first, Louis can perform the active task he described in the original conversation: inspect the representation, articulate the intuition in his own language, and compare it against the exact code or scientific account. Record objections and revisions. If a later small human reader study is warranted, obtain voluntary consent and define an evaluation protocol, audience and criteria before collecting participants' responses. No claim of general reader efficacy based merely on LLM ratings.

### 7.5 Phase 4: explanatory measurements, without turning density into a score

Explore descriptive measures only insofar as they distinguish meaningful cases.

At the discourse layer: relation type distributions; primary versus secondary attachments; distances in units/time between source and target; scope and overlap of relations; distribution and kinds of signals; local elaboration versus longer-range evidence/contrast/explanation relations. Normalise or stratify by corpus genre, segmentation and length; do not rank a 60-minute film against a 300-word passage by raw edge counts.

At the underlying layer: dependencies receiving independent warrants; types of cross-scale bridges; mechanisms accounting for distinct observations; competing explanations that remain viable; independently checked consequences; scope of conditions. A number of arrows in a diagram is not evidence that the mechanisms are richer.

At the correspondence layer: counts or qualitative breakdowns of warranted, conditional, unsupported, contradicted and missing inferential assertions; exact missing premises; relation mislabelling (e.g. motivation asserted as causal consequence); the new distinctions made available by a revision. Quantify only against a declared, finite set of relevant questions/claims. Otherwise the denominator of "all possible underlying relations" is undefined.

At the disclosure layer: per-checkpoint changes in the set of independently answerable questions; the number of previously seen observations whose *role* changes after a particular disclosure; reductions in alternative explanations under explicitly stated evidence assumptions. Consider whether a small addition supports multiple independent consequences. Measure changes over time rather than equating total relational richness with dramatic force. Any formula must be interpretable in a worked example.

At the human layer: accuracy and justification on the frozen questions, transfer versus recall, types of misconception, and perhaps subjective reports of surprise, coherence and explanatory satisfaction as *separate* observations. Do not assert that satisfaction measures truth. A reader may enjoy a chase with little explanation, learn through an unexciting exposition, or be persuaded by a false reveal.

One possible pilot quantity, not a definition of literary value: for a finite, predeclared set Q of independently adjudicated questions, define A(t) as the subset licensed by the evidence actually available at checkpoint t under an explicit audience model. Report A(t), new questions in A(t+) not in A(t−), and formerly accepted answers which must be retracted. In the Wend example, one question might be whether the same directory listing is sufficient to establish current output membership; another might be whether a clean directory proves a crashed required run completed. Do not impose transitive closure over arbitrary causal arrows. Any inferential entailment has to be demonstrable under the question's conditions. Show the proof or evidence chain and retain any unknown answers.

The aim is not to build a universal numerical "slop detector". The measures should sharpen disagreements, enable retrospective explanation and produce testable predictions. If a measure is readily gamed by adding rhetorical signals or edges, reject it for the task of manifest density even if it is a perfectly valid description of discourse structure.

### 7.6 Phase 5: lifting, remoulding, lowering

Only after the analytical pilot demonstrates that the representation exposes genuine distinctions should we investigate how to use it constructively.

Compare at least three workflows, using the same source evidence and target explanatory problem:

- **Direct prose revision:** a competent writer/assistant has access to the original text and source evidence. This is the baseline, not a deliberately weak "slop" output.
- **Structured analysis followed by prose:** lift D, U, M and an explicit disclosure order into a separate editable representation. A writer consults it to revise or compose prose. Preserve existing phrases which already work.
- **Modality-first elicitation:** lift the independently warranted account into contrasts, diagrams, executable examples or animation; elicit the human author's understanding and re-verbalise it, checking claims and relations against the representation and code.

Within the structured workflows, explore competing representation methods rather than prematurely committing to an eRST-derived DSL: labelled graphs with evidence references; small proof/inference objects and counterexample witnesses; explicit time-indexed state/knowledge transitions; symbolic paths or other code-native views where appropriate. These can coexist. The choice should be decided by which missing distinctions each representation recovers, not by elegance of notation.

The lowering process must preserve several forms of authored intent: topic and level of abstraction, deliberate omission, order of disclosure, chosen contrast, preferred phrasing and rhythm where it works, scope of the claim, and what the author finds worth pausing over. A deterministic renderer may help preserve some selected relationships or diagram geometry, but producing impeccable prose by traversing a graph is not the goal.

A useful feature would be to test proposed motivated language against an underlying evidence relation. If the author inserts "because" or "so", distinguish whether the actual relation is causal consequence, purpose, enablement, evidence or simply conjunction. If the reader is meant to draw a new conclusion after a diagram, require the diagram to distinguish the relevant alternatives. If the representation erases the difference, present a witness rather than inventing explanatory prose. This is analogous to checking a refinement without treating all language as formal proof.

Test whether the lift is lossy. Can an independent editor recover what distinguishes the cases from the representation, without reading the old prose? Does a lowered version retain the genuine claims and inferential links? Does manipulating the underlying account generate meaningful changes to the rendered explanation without overwriting authored wording unnecessarily? Can an independently chosen new example reveal a false or over-general explanation?

These tests are a direct continuation of the existing first-return lab. Before implementing new infrastructure, inspect its competing representations and rejected approaches. The distinctive new work is the discourse/substrate correspondence and causal/explanatory disclosure across corpora, rather than another isolated renderer.

## 8. A practical annotation and artifact contract

Use ordinary inspectable files under version control. The data contract should be minimal initially, versioned and revised as pilot failures demand. A possible schema:

- **Corpus record:** stable item ID, source, work/edition, commit or documentary episode/timestamp, copyright/access status, language, reference, selection reason.
- **Discourse record:** stable unit and span IDs, parent or relation endpoints, standard eRST relation/nuclearity, primary/secondary distinction, signal token IDs, annotator and status.
- **Visual/event record:** timestamp range, factual observation stated without interpretation, relationship to discourse spans, separate analyst interpretation and warrant.
- **Underlying claim:** stable ID, proposition, entities/states/events, level, domain, conditions, source evidence, status, conflicting alternatives.
- **Underlying relation/inference:** stable ID, type, premise set and conclusion or causal endpoints, conditions, witness/proof/experiment or source, confidence and limitations.
- **Correspondence:** discourse/signalling IDs, underlying claim/relation IDs, correspondence type, warrant status and explicit explanation of mismatches; multiple correspondences allowed.
- **Disclosure checkpoint:** time/turn/revision, available observations, audience assumptions, new warranted connections, unresolved alternatives, questions answerable and proposed evidence.
- **Question record:** exact question, rationale, context and prior assumptions, competing answers, independently checked answer/proof/trace, scoring rules and whether it is recall or transfer; train/development/held-out membership.
- **Revision record:** old/new version and exact changed units, intervention(s), effect on D/U/M/K, provenance and independent assessment.
- **Disagreement record:** independent interpretations, evidence from each, adjudication if reached, and open questions.

Use stable IDs and preserve raw observations. Keep the human annotations alongside generated analyses, not overwritten by them. Validate data referential integrity and timestamps. The checker should reject dangling endpoints, unknown relation labels, missing source references, a premise disclosed only later being counted as available earlier, or claims recorded as proven without an appropriate warrant. Where historical or causal feedback is involved, use explicit modelling rather than rejecting cycles indiscriminately. A validated schema does not certify the truth of its contents.

Suggested standalone layout (a proposal, not an existing repository):

    manifest-density/
      README.md
      ORIGIN.md                 # this originating brief plus selected verified messages
      research-questions.md
      prior-art/
      corpus/
        manifest.json
        blue-planet-iii/        # timecodes/authorised notes; no show redistribution
        wend-taxi/              # pinned source and version references
        mibz2-social-drafting/  # immutable transcript reference and revisions
      annotation/
        GUIDELINES.md          # eRST compliance and independent new layers
        discourse/
        underlying/
        correspondence/
        disclosure/
        disagreements/
      questions/
        development/
        heldout/
      experiments/
        variants/
        protocols/
        results/
      tools/
        validate.py
        compare.py
        render.py
      journal/
      report/
        technical-account.md
        for-louis.md
        reed-essay-draft.md

Prefer simple portable data and reproducible scripts to costly infrastructure. Use eRST-standard formats where appropriate rather than inventing a competing parser. Provide a readable derived view in addition to machine-readable data. Include raw annotations, exact source references and rerunnable validators. No public repo, commit, deployment, documentation patch, API usage charge, or new agent session is authorised by the drafting of this brief.

## 9. Reading programme and critical alternatives

The primary text is eRST, not a decorative reference. Study the relevant sections and compare their constraints with the actual proposed project. Keep the written-work engagement substantive enough that a Reed essay advances the existing series. The following are starting points, not a claim that the prior art has already been surveyed exhaustively.

- **Zeldes et al., 2025, [eRST: A Signaled Graph Theory of Discourse Relations and Organization](https://aclanthology.org/2025.cl-1.3/)**. Discuss what the framework represents and precisely what it does not. Compare primary tree, secondary edges and signals. Read the authors' account of SDRT, PDTB, CCR and the reasons for the enhanced representation; consult the cited works where a materially different approach matters.
- **eRST [project](https://gucorpling.org/erst/), [annotation guide](https://www.gucorpling.org/en/gum/rst), [GUM resources](https://github.com/amir-zeldes/gum/blob/master/rst/README.md)**. Inspect actual data and baseline tools; note relation/signalling restrictions and interannotator disagreements. Automated parsing is a candidate aid, not an adjudicator of biological truth or human comprehension.
- **Niko Tinbergen, 1963, [On Aims and Methods of Ethology](https://doi.org/10.1111/j.1439-0310.1963.tb01161.x)**. Four explanatory questions provide a particularly relevant counterweight to vague talk of reduction from chemistry to behaviour. Investigate when documentary sequences answer one question, combine several, or slide between them without the necessary evidence.
- **Machamer, Darden and Craver, 2000, [Thinking about Mechanisms](https://doi.org/10.1086/392759)**. Investigate what constitutes a mechanism and how entities/activities and their organisation contribute to explanation. Ask how much of a mechanism the exposition must disclose for a viewer's inference to be warranted.
- **Aristotle, [Poetics, Parts IX–XI](https://classics.mit.edu/Aristotle/poetics.1.1.html)**. Optional literary comparison: the relation of surprise, causal succession, reversal and recognition. It provides a way to situate the detective-reveal analogy historically without making a mere invocation of classical vocabulary into an explanation.
- Look at work on counterfactual and causal explanation, abductive reasoning and the construction of situation models/causal situation models in discourse comprehension. Search primary scholarly sources rather than presuming the proposed framework is novel. Keep likely relevant approaches distinct and report the actual contribution to the project. One useful contrast is a formal causal model versus a rule of logical entailment: inference from effects back to a cause is not causal production by the effects. Use probabilistic or counterfactual models only where assumptions are warranted.

There are several competing explanations for an apparent effect of manifest density: suspense or surprise without mechanism; aesthetic imagery; emotionally salient subject matter; background knowledge; readability or fluency; recognition of a known pattern; ordinary cognitive load; and the illusion of explanatory depth. Do not set those aside by definition. The project should identify which of these can explain cases that are otherwise attributed to logical density. It may turn out that "manifest density" needs to be split into several concepts, and the preferred way of arranging disclosure differs substantially between a scientific documentary, a program tutorial and a conversation.

## 10. How to write the eventual Reed essay

The exposition should enact the idea it investigates, not announce it in abstract terminology and then provide a collection of percentages. Start from Louis's observation about biology and detective fiction, in his own terms. Give the reader the nature of the puzzle before introducing eRST or an annotation architecture.

A possible progression:

1. **An apparent resemblance.** Describe a particular, verified moment in a nature documentary that feels like a detective reveal. What is the viewer led to observe? Why is there dramatic weight? What changes when the mechanism is disclosed? Resist attributing specific causal structure before the actual programme analysis.
2. **The writing problem from which the thought arose.** Return to the Wend tutorial, the feeling of density added through mannerisms instead of warranted connections, and Louis's attempt to get out of prose by lifting into another medium. Distinguish being difficult to parse from having nothing substantive to parse.
3. **The first distinction.** Make the difference between the arrangement of the prose and the mechanism being presented intelligible. Use an exact pair of contrasting cases, such as the same directory whose membership changes after a corrected rerun. Do not begin with a symbol legend or a table of labels.
4. **The second distinction.** The reader can infer backwards from clues to mechanism and forwards to consequences; the mechanism's causal direction remains different from the reader's order of discovery. Introduce the biological distinction between mechanistic, developmental, functional and evolutionary questions only as the observations call for it. A cause in the world is not the signal of cause in the sentence.
5. **Why eRST matters.** Introduce the published theory at the point where the reader needs to examine how several relations are signalled and organised across discourse spans. Use an actual annotated passage. Show one relation captured by ordinary tree structure and one warranted secondary relation, if found. Then show a relation that eRST cannot warrant or express as an underlying causal connection. This is the genuine engagement with the written work.
6. **Three different windows on explanatory work.** Present actual results from the documentary, original tutorial and social-drafting transcript. The third should display a before/after change, including the author's concrete intervention. Let the original question reappear in the analysis rather than treating the corpora as illustrations of a predetermined law.
7. **A reveal which might be false.** Show a case where a rhetorically coherent explanation conceals a missing premise or unsupported cause. In science and software a feeling of closure cannot do the evidential work. This is what makes the proposed two-layer study important.
8. **An opportunity for the reader to reason.** Supply a contrast or transfer question before showing the answer. In the taxi case, ask about the clean-looking directory after a failed run. A reader who has really acquired the distinction can reason about a case they were not explicitly taught. Where results permit, compare actual comprehension, not merely predicted comprehension.
9. **The constructive implication.** Only then return to lifting and lowering. Explain how an intermediate account could preserve substantive distinctions, and how an author could arrange their disclosure through prose, diagram or film. Explain what the experiments showed and what they did not. The authorial decisions must remain visible.
10. **An unresolved question.** State what would falsify or refine the conjecture and which phenomena still resist the representation. If the work has not yet established a method for improving writing, say that. The essay's merit is not conditional on a positive result.

The final essay should preserve the authorial specificity of the observation, and should not be written as another general-purpose agent prompt, an essay about "AI slop" in the abstract, a new manifesto about graphs, or an assertion that a generic rhetorical parser can generate insight. Publish nothing from this brief alone. Use its structure to motivate the study; write only once the case analysis supplies material worth saying.

## 11. Definition of completion and continuation

A first bounded milestone should produce:

1. A pinned corpus manifest including the original source problem, eRST primary sources and exact example identities. Include which programme materials cannot yet be accessed; do not fake coverage.
2. Three initial annotated analyses, one in each available corpus, with source evidence, independent D and U, M correspondences and disclosure checkpoints.
3. A fully worked, independently checkable example from software, including the correct inferential link, at least one false link or missing distinction, and a new question which disambiguates interpretations.
4. A documentary case analysis that treats the actual subject and scientific warrants seriously, distinguishing the mechanism from narrative construction and historical explanation; if access is unavailable, an explicit uncompleted item with independent work on other cases.
5. The independent analysis of successive draft states in a selected part of SOCIAL-DRAFTING.md, and a held-out comparison that tests whether identified changes in explanatory connections recur.
6. A short report of counterexamples, annotation disagreements, limits of eRST and scope of underlying causal reconstruction, without retrospectively redefining the theory to be right.
7. Reproducible annotated data, versioned guidelines and validators; a minimal user-readable comparison rather than an elaborate frontend.
8. A dense technical account and a separate intuitive account for Louis. In both, explicitly separate proved/verified facts, supported interpretations, speculative extensions and human-comprehension claims.
9. A proposed Reed essay only as a draft, grounded in the actual results. If the main hypothesis fails, write the negative finding instead of an inspirational essay.

After this milestone, decide whether the remaining episodes, bigger comparative corpus, formal representation or human reader study deserves continued work. A negative result is not a failure of the project. If the analysis reveals that documentary drama is predominantly independent of the purported causal convergence, preserve that. If eRST can already capture more of the inferential distinction than expected, document it rather than inventing a redundant supplementary layer. If an explanation has substantive richness but no dramatic effect, that limits claims about storytelling rather than negating its technical correctness.

In particular, do not propose that Louis supervise a raft of new agents tonight. This is the standalone brief to carry forward, preserving the entire original question and the rationale for the investigation. It can later become the starting document for a dedicated research project, with separately checkpointed empirical work, without reopening unrelated decoder and release workstreams.

---

## Final working thesis, to scrutinise rather than assert

The substance of a good explanation is not exhausted by the propositions it contains, nor by the rhetorical relations it places between them. A body of material possesses causal, logical, historical and mechanistic dependencies. An exposition has a structure of its own, which can make these dependencies perceptible to an audience in a particular order. A reveal may be the moment at which the relations become available, transform the relevance of earlier observations, and enable the audience to reason about what it has not yet been told.

This is the sense in which density might become manifest. It is also the sense in which mere density of language can be counterfeit.

The value of eRST is to make one side of that relationship inspectable; the value of independently grounded accounts and counterexamples is to make the other side answerable to the world. The value of the author's struggle to re-verbalise an intuition may be that it connects those two without reducing either to the other.

The research is to find out whether this is true, in the actual examples that motivated the thought.
