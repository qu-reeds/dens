I think your proposed deliverables describe a good implementation stack. I would be reluctant to make them the product.

Having reread the original research brief, the implementation, both independent reviews, the Lean investigation, the construction experiments and the new work on visualising the annotations in PR #6⁠￼, I think there’s a more ambitious possibility.

Dens could become an environment for designing explanations.

An environment in which a writer can manipulate what their audience will encounter, discover particularly revealing examples, arrange the order in which things become intelligible, and experiment with different presentations of the same underlying material.

I’ve made a small working demonstration of one capability I think belongs in that product.

1. An example of what I would want dens to do

dens-rehearsal.html⁠￼

Open this in a browser. It uses the actual Wend tutorial fixture and lets you choose between two editorial intentions:

* Make the difference obvious.
* Save it for a reveal.

It searches for suitable examples, lets you remove individual observations, change what the reader gets to see, and examine the consequences for the explanation.

The search and interaction logic work locally. I tested all 23 eligible subsets under both intentions and all three observation modes, and checked the unmodified results against the repository’s recorded outputs. I couldn’t visually inspect the rendered page because the browser executable is unavailable in this environment.

This is an independent product experiment. It doesn’t invoke Lean or an LLM, and the suggested passages use templates.

Something interesting I found while making it

The Wend investigation concerns two ways of losing data:

* Joining files before all the contributions have arrived.
* Overwriting an earlier contribution with a later one.

Look at the actual experimental results⁠￼.

Pickup month	Correct execution	Early join	Overwriting
January	4	3	1
February	3	2	1
March	2	2	2

Suppose you’re writing the tutorial.

Which month should you use to explain the difference between these mistakes?

March is a terrible choice. Both bugs produce the correct answer.

January works perfectly well.

February works equally well and requires fewer observations. It is the smallest unmodified example in the fixture that distinguishes all three mechanisms using only the output count.

You could write:

February’s file contains two February trips. March’s file brings a third.

Join too early and you get two. Let March overwrite February and you get one.

There should be three.

That’s a fairly economical explanation of two different bugs.

Now suppose you want to create a little mystery instead.

The data contains two trips dated 31 January, one recorded in January’s file and the other in February’s.

Keep just those two.

	Correct execution	Early join	Overwriting
Count	2	1	1
Dates	31 Jan, 31 Jan	31 Jan	31 Jan
File of origin	January and February	January	February

Suddenly the example becomes interesting for exactly the opposite reason.

There were two trips on 31 January. Now there’s one.

Did we count too soon, or did we overwrite a file?

Even the date won’t tell us. We need to know which file it came from.

Then introduce the filename convention.

The provenance of the data, which previously looked like an administrative detail, becomes essential to understanding the failure.

The same data supports two very different pieces of exposition, depending on what the author wants to happen in the reader’s mind.

I think this is much closer to what dens ought to be able to produce.

The fixture was already there. Neither of these editorial objectives was specified in its ten research questions. A relatively small search over alternative examples exposed them.

⸻

2. I would return to your original idea about lifting and lowering

Something struck me when rereading the original research brief⁠￼.

Your starting point was a dissatisfaction with the way LLM prose had evacuated the author’s own engagement with the subject.

You proposed lifting the material out of prose into something that could be manipulated and understood, and subsequently lowering it back into language.

The mibz2 film was important because the geometric work of making it forced you to recover an intuition. You then had to grapple with how to express that intuition in words.

You even entertained the idea of disallowing words in the intermediate representation, effectively making the author play charades with their own understanding.

I think the subsequent research programme has drifted somewhat away from this original insight.

It has become increasingly concerned with verifying representations of explanations after somebody has already supplied them.

There is considerable value in that. But the formative experience of working through the material is arguably the more interesting product opportunity.

Imagine a writing tool in which the most useful thing it can do is delay the production of prose.

You give it the implementation, observations, source material and whatever you have written so far.

It helps you work out what is actually interesting.

Only then do you decide how to say it.

3. Four different products dens could become

I would seriously consider four alternatives before committing to an interface.

Product	Primary user activity	Distinctive capability
An explanation workbench	Investigating and understanding material	Discover illuminating contrasts, examples and mechanisms
An editorial environment	Drafting and revising	Show what becomes accessible, disappears or changes meaning during revision
An explanation compiler	Producing several accounts of one subject	Generate different ordered disclosures for different audiences and media
A reasoning service for writing agents	Delegating research and writing	Search, compare and verify alternative explanatory strategies

These can share a mathematical foundation. They imply very different priorities for the first release.

I would start with the first, deliver some of the second, and build the fourth as the programmable interface to both.

The third is where I think the project could ultimately become quite extraordinary.

A. The explanation workbench

This is my strongest recommendation.

The author begins with material rather than a blank document.

Possible inputs include:

* A Git repository.
* An experimental notebook.
* A research paper.
* A collection of technical notes.
* An existing tutorial.
* A video script.
* A conversation in which something was worked out.

Dens extracts and grounds an initial account, incrementally and subject to correction.

The interface offers the writer operations such as:

Writer’s request	What dens investigates
Show me why this matters	Consequences and downstream dependencies
What would happen without this?	Counterfactual changes
Find me an example that makes this obvious	Distinguishing witnesses
What is surprising about this?	Expectations violated by the evidence
What connects these two things?	Shared mechanisms and intervening dependencies
Could I explain this more simply?	Smaller sufficient examples and alternative derivations
What have I taken for granted?	Dependencies supplied only by the audience model
What else could explain this?	Competing accounts and discriminating observations
Is there a better place to introduce this?	Alternative disclosure schedules

These are operations I would put directly in front of a writer.

I wouldn’t ordinarily ask them to inspect an eRST parse, supply a question ID or learn the difference between R_same and c_same.

The representation needn’t always be a graph

This is important.

The best representation of a particular dependency might be:

* Two executions running side by side.
* A truth table.
* A sequence of diagrams.
* A pair of examples differing in one feature.
* A timeline.
* A provenance table.
* An interactive diagram with a removable component.
* A small runnable mathematical model.

A universal knowledge graph forces the author to mentally translate every subject into the same visual vocabulary.

I would instead have dens choose an appropriate representation for the reasoning operation being attempted.

The underlying calculus can stay uniform while the author manipulates objects native to their subject.

For mibz2, I want to see the rows and journeys.

For Wend, I want to see files arriving, paths being constructed and the data that survives.

For the skate, I want to see the relationship between depth, temperature, developmental time and the distributions of egg cases, together with the qualifications attached to those relationships.

The representation should help me think about the subject.

B. An editorial environment that understands revisions

Consider an ordinary text diff.

It tells you which words were removed and added.

I would like dens to give me a diff of what the reader can subsequently understand.

For example, the actual drafting history of mibz2 post 9 might produce something like this.

⸻

Revision 056 → 062

	Editorial effect
Gained	The origin of the term first return
Gained	Why packing benefits cache capacity
Lost	Why the return is called first
Still implicit	What a hop actually does
Still missing	Why different rows can share a dictionary word

An opportunity

Rows 13 and 14 emit identical words but lead to different destinations. Showing them together would motivate both the dictionary and the separate destination index.

Possible replacement

We can share the word. We still need to remember where each journey ends.

⸻

The terms of comparison here correspond to the actual draft investigation⁠￼.

The final opportunity comes from inspecting the executable evidence.

This would be useful integrated into a Markdown editor, a GitHub review, an IDE or a writing agent’s revision loop.

I particularly like the idea of an author being able to protect a piece of understanding across revisions.

For example:

Preserve the reader’s ability to explain why packing is optional.

They can then freely shorten, restructure, translate or rewrite the passage.

Dens watches whether that capability survives.

This is a much more meaningful constraint on an LLM rewrite than telling it to preserve all important information.

C. An explanation compiler

This is the longer-term possibility.

Suppose the author has established a sufficiently well-grounded account of a subject.

They might then want:

* A 250-word introduction.
* A 90-second explanatory film.
* A sequence of social posts.
* A reference manual.
* A worked tutorial.
* A more technical account for specialists.
* A conceptual diagram with almost no text.

These are different disclosure programmes over substantially overlapping material.

flowchart TD
    S["Evidence and source material"] --> M["Executable account"]
    M --> I["Author's chosen insight"]
    I --> P["Disclosure planner"]
    P --> A["Tutorial"]
    P --> B["Film storyboard"]
    P --> C["Short explanation"]
    P --> D["Interactive example"]
    A --> V["Check what each account preserves"]
    B --> V
    C --> V
    D --> V

The author might choose which properties must survive every rendering and which are peculiar to a particular medium.

A film can demonstrate a spatial dependency without naming it.

A diagram can simultaneously present relationships that prose must introduce sequentially.

A tutorial can require the reader to perform an operation.

A social post may depend on a previous post having established a premise.

The mathematical research could eventually enable dens to reason about these differences.

I think this is a compelling interpretation of your original lifting and lowering idea.

D. A reasoning service for writing agents

I would also design this from the outset to work with existing writing agents, including Codex.

But I wouldn’t simply wrap the existing CLI in MCP and regard the integration as complete.

The agent should be able to ask substantive questions.

For example:

examples = account.distinguish(
    alternatives=[
        early_join,
        overwrite,
        correct_execution,
    ],
    observable=output_count,
    minimise=number_of_trips,
)

Or:

reveal = account.arrange(
    initially_ambiguous=[early_join, overwrite],
    distinguish_by=file_of_origin,
    preserve=existing_observations,
)

Or:

changes = account.compare(
    original,
    revised,
    audience=python_programmer,
    preserve=[explain_filename_safety],
)

These are hypothetical interfaces.

The important thing is that they would return evidence, examples, alternative constructions and reasons for preferring them.

The writing agent could then use its linguistic capabilities to express something that dens had helped it discover.

That division of labour is attractive. LLMs are already quite capable of producing candidate language. I would invest dens’s development effort in discovering what the language ought to accomplish.

4. What the mathematics could uniquely enable

I think there is a missing mathematical layer between the current calculus and the most interesting product.

It concerns distinguishability.

Suppose there is a collection of possible accounts of a phenomenon:

H=\{h_1,h_2,\ldots,h_n\}.

An example x produces observations under each account.

Let O denote what the writer chooses to expose to the reader.

Two accounts are observationally equivalent for this example when

h_i \sim_{x,O} h_j
\iff
O(h_i(x))=O(h_j(x)).

This induces a partition of the possible accounts.

The author can manipulate that partition by changing:

* The example.
* The information shown.
* The representation.
* The order of disclosure.

The important thing is that this gives you constructive operations.

Find the smallest example that distinguishes two mechanisms

For the Wend example let a and b be the contributions from the first and second files, respectively, both positive.

Then, under the specified execution assumptions:

\begin{aligned}
\text{Correct} &= a+b\\
\text{Early join} &= a\\
\text{Overwrite} &= b
\end{aligned}

All three counts are different precisely when

a\ne b.

The smallest positive integer example therefore requires three trips, partitioned as 2+1 or 1+2.

This is an example-selection theorem.

It tells the author which example to use before any prose is written.

Find the smallest example that conceals a distinction

For the reveal, we want the two faults to be initially indistinguishable.

a=b.

The minimum is now 1+1.

If the dates also agree, then even revealing the dates preserves the ambiguity. Introducing source identity resolves it.

The writer can therefore deliberately construct this progression.

flowchart TD
    A["Three possible executions"] --> B["Reveal the count"]
    B --> C["Correct execution"]
    B --> D["Two possible faults"]
    D --> E["Reveal the date"]
    E --> F["Both faults still possible"]
    F --> G["Reveal the source file"]
    G --> H["Early join"]
    G --> I["Overwrite"]

This is particularly interesting because an ambiguity can now be either an editorial failure or an intentional resource, depending on the desired disclosure sequence.

A conventional clarity optimiser would have difficulty knowing which the author intended without this account.

Find a piece of information that does several jobs

Each candidate disclosure can distinguish some subset of the outstanding alternatives.

If a disclosure d separates the pair h_i,h_j, write

(h_i,h_j)\in S(d).

A planner can search for a small set of disclosures whose combined distinctions cover the ones the author cares about.

This opens up the use of established mathematics including:

* Separating families.
* Minimum test sets.
* Set cover.
* Decision trees.
* Program synthesis.
* Counterexample generation.
* Constraint solving.
* Experimental design.

The connection to existing work is worth exploring seriously. Brown University’s Examplar, for example, checks student-written examples against correct and deliberately incorrect implementations to expose misunderstandings. There is explicit research on conceptual mutation testing for this purpose. 

There is also relevant empirical research on choosing worked examples. A 2025 study found that the ambiguity of the problem selected for exemplification affected learning and misconceptions, including when students received supplementary verbal explanations. 

I would investigate turning this research around.

Given the thing I want somebody to understand, can the machine discover an unusually good example with which to teach it?

That is a much more interesting computational objective than counting the explanatory links present in a paragraph.

5. How this relates to the existing calculus

I wouldn’t throw away PR #3.

I would give it a more specific job within a larger architecture.

Mathematical component	Responsibility
Domain model	What can happen, and under which assumptions
Witness calculus	Which explanatory uses are warranted
Distinguishability analysis	Which examples expose consequential differences
Discourse model	How those examples and dependencies are introduced
Accessibility model	Which reasoning operations are available at a given point
Construction search	Which combination and ordering of disclosures achieves the author’s intention

The distinction between these layers is important.

There is a danger that merely distinguishing alternative hypotheses becomes another inadequate definition of understanding. You may acquire a deeper understanding of a theorem without previously entertaining any incorrect hypothesis about it.

I would therefore preserve the positive witness enrichment semantics too.

The new machinery should support several kinds of gain:

* Discrimination — I can now tell these cases apart.
* Explanation — I can now account for something I already knew.
* Unification — I can now see why several apparently unrelated things occur.
* Transfer — I can now reason about an unfamiliar case.
* Qualification — I can now identify the limits of a previously accepted generalisation.
* Reinterpretation — I can now see the significance of something encountered earlier.

These are possible editorial objectives. They needn’t be collapsed into one universal score.

Where eRST fits

Both Claude’s independent investigation⁠￼ and my own⁠￼ found that the discourse parse has very little influence over the existing derivations.

Claude’s experiment using discourse structure as a hard accessibility constraint also blocked the very skate reveal the instrument was meant to model. That experiment has limitations, including the absence of its original probe scripts, and I would treat it as exploratory.

I would investigate a different role for eRST.

Use it to reason about the presentation of an already discovered explanatory opportunity.

For example, given the identical-word/different-destination example in mibz2, the writer could present it as:

* A contrast between two rows.
* Evidence for the necessity of the destination field.
* A problem followed by a solution.
* A concession that sharing is possible only up to a point.
* A delayed answer to a question raised earlier.

Those are genuinely different authorial choices, even when they carry similar underlying domain information.

The eRST analysis could also help identify which attachment points make an insertion natural, which surrounding sentences need rewriting, and where a reference back to an earlier observation would be useful.

This gives rhetoric an important job while leaving mathematical truth and causal warrant to the domain model.

6. What existing tools don’t generally offer

There are several useful neighbouring categories.

Writing assistants such as Grammarly already provide readability analysis, concision suggestions and generative rewrites. Quarto lets authors embed executable calculations and observations directly within narrative documents. 

There are also tools for programming education, interactive explanations, computational notebooks, argument mapping and proof assistants.

Dens should borrow from these liberally.

I would define the intended differentiation by a combination of capabilities.

Existing capability	What I would want dens to add
Rewrite this paragraph more clearly	Find a different example which makes half the paragraph unnecessary
Execute this notebook	Search its executions for an illuminating distinction
Draw this dependency graph	Identify one mechanism that would connect several previously introduced observations
Check this technical claim	Find a counterexample to the implication a reader might reasonably take from the wording
Summarise this material	Determine which explanatory capabilities the summary sacrifices
Check that a proof is valid	Find an alternative proof or witness which makes a consequential distinction accessible
Generate a tutorial	Construct an ordered experience that leaves the learner able to solve an unseen task

An LLM can sometimes do all of these when prompted well.

The justification for dens would be the ability to make those operations systematic, inspectable, reproducible and independently checkable against the available material.

I wouldn’t claim that no existing system has any of these capabilities. The opportunity is in combining them into an authoring workflow.

7. What I would actually ship

I would make the first release quite opinionated.

Ship an author-facing experience

A local workspace that accepts a Git repository, Markdown document and associated evidence.

The initial screen might offer four operations.

	
Explore	What is worth explaining here?
Demonstrate	Find me an example that makes it apparent.
Arrange	Let me decide how the reader discovers it.
Revise	Show me what this edit gains or loses.

The output should be an example, a diagram, a proposed edit, a comparison or a passage that the writer can actually use.

Ship an agent interface

A small set of high-level operations callable through Python and an agent protocol.

The CLI can remain available for scripting and automation. I’d treat it as one client of the system.

The most immediately valuable agent integration might be a step between research and drafting.

Before writing the explanation, use dens to find a minimal distinguishing example, a shared mechanism, an important qualification and a plausible misunderstanding. Return the evidence for each.

The agent receives substantive material to work with before committing to an arrangement of prose.

Ship a portable explanation project

I do think a machine-readable representation is important. I would make it an enduring project document rather than a dossier of annotations for one passage.

It should preserve:

* Source references and executable evidence.
* The interpretation of domain objects.
* Alternative explanations and counterexamples.
* Examples worth retaining.
* Intended audiences.
* Authorial decisions.
* Disclosure plans.
* Relationships between multiple renderings.
* Tests for what must survive revision.

Crucially, it should survive wholesale changes to the prose.

The current case directories are organised substantially around existing texts. I would invert that relationship. A project owns the material and the explanatory intentions. A text is one rendering of them.

Keep the following primarily as research infrastructure

Component	My recommendation
Lean library	Public, reusable, versioned and tested. An implementation and assurance layer.
eRST parser and annotation utilities	Internal analysis capability with an optional inspection view.
D/U/M/Q JSON files	Retain for interchange, reproducibility and research. Hide from routine authoring.
Annotation runbook	Use to implement and evaluate interpretation strategies.
Corpus experiments	Evaluation and hypothesis generation.
Effect quantale investigation	Mathematical research until a concrete product requirement depends on it.
Existing research commands	Developer tools and regression tests.
Docs site and blog	Explain findings, demonstrate cases and document the programmable surface.

I would still publish the Python and Lean packages where useful. I just wouldn’t define success by having published them.

8. The demonstration I would require before calling dens a product

I would build a demonstration called Find the explanation.

Start with an unfamiliar piece of software that has a real, moderately subtle design decision.

Give the system:

* The repository.
* Its tests and example inputs.
* The intended audience.
* A short writing objective.

Do not give it a hand-prepared question set, a completed knowledge graph or the example that the demonstration is expected to discover.

Require it to perform the following.

Stage 1 — Discover

Identify two plausible interpretations of the implementation that would predict different behaviour in some circumstances.

Find a small, executable example that separates them.

Stage 2 — Show

Present the example in a representation a writer can manipulate.

Allow the writer to remove information and see when the distinction disappears.

Stage 3 — Construct

Produce two possible arrangements.

* An immediately intelligible explanation.
* A version that initially conceals the crucial distinction and subsequently reveals it.

Both must remain grounded in the same evidence.

Stage 4 — Revise

Ask an LLM to shorten the explanation by 30%.

Dens must identify whether a consequential distinction was lost and suggest a repair compatible with the shorter length.

Stage 5 — Test

Give independent readers unfamiliar examples that require applying the principle.

Compare four conditions:

1. An experienced author working with the source material.
2. An LLM editor with the source material and the same time or token budget.
3. An LLM editor with the existing dens annotation and verification machinery.
4. An LLM editor with the new constructive search capability, or an author using the workbench.

Measure transfer accuracy, misleading interpretations, reading time, author effort and words required.

Keep the evaluation tasks hidden from the writing process.

I would additionally record how often dens discovers an example or distinction that the author independently judges worth incorporating.

That last measure matters because a product can be extraordinarily useful to a writer even if its benefits are not fully captured by a comprehension questionnaire.

What would convince me?

Suppose I gave dens a repository I’d been working on for six months.

It came back with a small example, grounded in the source code, that made me think:

Oh, that’s a much better way of explaining it. I hadn’t thought of showing those two things together.

Then it helped me preserve that insight as I turned it into a diagram, a paragraph and a sequence of shots for a film.

That would be an achievement.

If I had to spend two hours annotating my intended explanation before it could tell me whether I’d expressed everything I’d annotated, I would regard the product experiment as having failed.

⸻

9. The direction I would choose

There is a fairly radical implication here.

The best editor for an explanation may be an editor of examples.

A paragraph can be empty because the author hasn’t found the right thing to show. No amount of work on its sentences will fix that satisfactorily.

The two identical banana words with different destinations.

The two January trips with the same date but different origins.

The current that impedes a mother and potentially benefits her egg.

Each is an arrangement of material that makes a relationship visible. Once you have found it, much of the writing becomes easier.

This is also why I wouldn’t make the project exclusively about technical documentation. Executable software is an excellent first domain because you can establish so much independently. The longer-term ambition could encompass scientific communication, essays, teaching, documentary construction and visual explanation.

The central product promise I would explore is:

Dens helps you discover what to show, what to connect, and what to leave for the reader to work out.

The mathematics earns its place by doing searches a writer would struggle to conduct unaided, finding counterexamples the writer hadn’t considered, and preserving distinctions through changes of representation.

That, to me, is a much more exciting destination for the research than a discourse linter, however sophisticated its type system.