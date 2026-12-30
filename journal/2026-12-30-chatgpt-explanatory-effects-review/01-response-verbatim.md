Louis, I think there is something genuinely interesting here. **I would continue the research, but I would change what counts as progress.** The most promising part is the possibility of identifying a small piece of writing that makes several previously disconnected things intelligible. The least convincing part is the amount of semantic intelligence currently supplied by the annotator.

I went through the original briefs, PR #1, the Python implementation, the annotations and the private Blue Planet III subtitles. I also ran some additional experiments against the implementation.

I made you an interactive companion so you can actually inspect what happens in the documentary examples.

**[dens-reading-guide.html](sandbox:/workspace/scratch/1b8175fc2587/dens-reading-guide.html)**

You can step through both sequences, see which questions become answerable at each moment, switch off implied connections, and change the standard of evidence. It includes links to the corresponding private subtitle lines, worked editorial examples and reproducible Python checks. I tested the interactive logic, although I couldn't visually inspect the rendered page because the local browser failed to launch.

One important qualification. I could access the merged Python investigation, but the subsequent local Lean branch and commit `28cb456` aren't on GitHub. I can assess the mathematical claims in the handoff, but haven't independently inspected those proofs. The distinction matters here.

# 1. What has actually been built?

The cleverest decision in the project so far is to maintain two separate representations of a piece of writing.

| Representation | What it describes |
|---|---|
| **D — discourse** | What the writing presents as connected, using eRST |
| **U — underlying knowledge** | What is actually connected, according to evidence, mechanisms and logical dependencies |
| **M — mapping** | Which parts of the writing disclose which parts of that knowledge |
| **Q — questions** | What a reader ought to be able to work out |
| **K(t) — reader state** | What becomes available to the modelled reader as the writing progresses |

The last of these is where your programming analogy starts to become productive.

Imagine a program carrying a state through successive operations. Some operations introduce values. Others require values already established. Still others establish relationships between existing values.

Here, the values are propositions and observations, and the operations include making reasons and dependencies available.

The important distinction is that you can have two states containing exactly the same facts, yet one of them permits reasoning that the other doesn't.

**I was able to demonstrate this with the existing Python implementation, independently of the subsequent Lean work.**

# 2. The strongest demonstration of your “how true” idea

Consider the Wend tutorial.

The reader has already learnt that:

- Two input files can contain trips from the same pickup month.
- The original output path depends on pickup month.
- Each input file has a distinct publication year and month.
- The corrected output path includes that publication identity.

The tutorial asks whether two files can overwrite one another and prints `sometimes` and `never` for the two designs.

Then it explains what those answers mean.

The potential failure is quite subtle. The reader has been given the ingredients of the explanation, the result and a restatement of the result.

What is missing is the operation that connects them.

An alternative I would try is:

> January’s trips can turn up in both files. Name the part by pickup month and both writers get the same path. Name it by the file’s publication year and month and the paths must differ, because that pair identifies the input file.

Now the reader can see why the answer changes.

### I tested this directly

I took the [existing Wend map](https://github.com/qu-reeds/dens/blob/master/cases/wend-catch/M.json) and changed just two explanatory relations from implied to explicitly disclosed. I left the claims, underlying knowledge, questions and audience untouched.

I ran the strict interpretation, which only credits what is stated or exhibited.

| Interpretation | Warranted claims | Questions answerable |
|---|---:|---:|
| Original | 25 | 3/10 |
| Make the collision reason explicit | 25 | 4/10 |
| Make both reasons explicit | 25 | 5/10 |

**The warranted claims were identical at every point in the two complete timelines.** I checked the actual dictionaries of claims and derivations, rather than just their sizes.

This is quite a pleasing result.

It gives you an executable instance of the distinction you were getting at with Wittgenstein. A proposition can acquire greater explanatory significance without acquiring a different truth value or requiring the reader to accept additional factual propositions.

There is an important limitation. I changed the interpretation supplied to the machinery. It remains to be established whether the proposed wording produces that interpretation in a fresh reader.

That gap is central to the whole project.

# 3. What the Blue Planet III investigation actually found

The skate sequence is much more interesting when you can see the relationship between the narration, the passage of time and the dependencies.

I matched the IDs against the [private episode 5 subtitles](https://github.com/qu-reeds/dens-corpus/blob/master/blue-planet-iii/s01e05.en.srt#L1383-L1560).

## The skate nursery

| Time | What happens | What becomes intelligible |
|---|---|---|
| 33:11 | A skate climbs far above its usual habitat | Something unusual needs explaining |
| 33:27 | She struggles against the current | The journey appears costly |
| 34:13 | We discover she is seeking somewhere to deposit an egg | Why she is making the journey |
| 35:31 | We discover a vast accumulation of egg cases | Many other animals have used this place |
| 35:56 | The narration raises the choice of location | Why this particular mountain? |
| 36:18 | The mountain is identified as volcanic | A potential mechanism appears |
| 36:35 | Warmer water accelerates development | Why the site may attract skates, and why so many cases have accumulated |
| 36:47 | A model supplies the magnitude of the difference | The practical significance of the temperature difference |
| 36:51 | The volcanic mechanism is explicitly connected | How the geology affects incubation |
| 36:57 | The advantage of shorter incubation is drawn out | Less time exposed to potential hazards |

The central structure looks something like this.

```mermaid
flowchart TD
    A["An active volcano"] --> B["Warmer water near vents"]
    B --> C["Faster embryo development"]
    C --> D["Shorter incubation"]
    D --> E["Less time exposed"]
    C -.-> F["A reason to choose this site"]
    F -.-> G["Repeated use of the nursery"]
    G -.-> H["Accumulation of egg cases"]
```

The dotted connections are explanatory hypotheses requiring qualification. This is my simplified rendering of the account, including an intermediate connection between repeated use and accumulation.

The genuinely interesting thing is that, once you get to the bottom of the sequence, **the earlier observations mean something different to you**.

The ascent has become an investment. The mountain has become an incubator. The accumulation of cases has become possible evidence of a recurrent reproductive strategy.

That is much closer to your original conjecture about density than counting propositions per sentence.

### But there is an even better piece of writing hiding in this example

Remember the current she was struggling against?

The scientific account considered by the investigation also gives currents a possible beneficial role. They might oxygenate the eggs and remove waste.

The documentary presents the current as an obstacle and leaves that second possibility unused.

Consider adding something like:

> The current she had to fight on the way up may be part of the attraction. Once she leaves, it could keep bringing oxygen to her egg.

I find this a particularly good example of the writing you are trying to characterise.

A detail that seemed to be merely dramatising the difficulty of the journey acquires a second explanatory role. The mother and the egg have different requirements. The observer's interpretation of the same physical phenomenon changes.

There is economy, a reversal, an explanatory mechanism and a reason to remember the earlier detail, all in two sentences.

**This is the sort of opportunity I would want dens to discover and propose to an author.**

The underlying annotations already contain enough information to suggest it. The construction machinery doesn't yet have a satisfactory way of recognising its particular editorial value.

## I found a revealing problem when I tested it

I introduced that alternative explanation into a copy of the skate interpretation, using the existing domain relations, and withheld the warmth-based explanation for site selection.

The checker then produced these two results simultaneously.

- It recognised that the use of the nursery had an explanation.
- It marked the question *Why would skates lay on this mountain?* as unanswered.

Why? Because [the question definition](https://github.com/qu-reeds/dens/blob/master/cases/bp3-e05-skate/Q.json#L29-L36) specifies the warmth explanation as its required answer.

The oxygen explanation is in the knowledge graph, but the question doesn't accept it.

Changing the question to accept either explanatory route fixes this.

That exposes a fundamental weakness. **The instrument can be biased towards reproducing the explanatory account anticipated by its designer.** A genuinely insightful reinterpretation of the material may receive less credit than the expected one.

For a writing instrument, that's a serious consideration.

## The clownfish example

This one is smaller and arguably an even cleaner editorial diagnosis.

At around [45:34 in episode 1](https://github.com/qu-reeds/dens-corpus/blob/master/blue-planet-iii/s01e01.en.srt#L1565-L1608), the narration has explained a sequence involving coral, heat stress, algae and starvation.

It then switches back to the clownfish's anemone, which is also bleaching.

The eRST parse records the correspondence between the two outcomes. But the explanation has changed subjects without establishing that the relevant underlying dependency transfers to the second animal.

The natural repair is something like:

> The anemone hosts algae too. In this heat it can lose them, and with them its colour.

I tested the two components of that repair separately.

| Addition to the supplied interpretation | Can it explain the anemone bleaching? |
|---|---|
| Neither | No |
| Anemones also host the algae | No |
| The causal rule alone | No |
| Both | Yes |

This is useful. It identifies a missing conceptual bridge with considerably more precision than a generic recommendation to improve clarity.

It also illustrates why rhetorical coherence can conceal explanatory incompleteness.

# 4. How much work is eRST actually doing?

This was one of the things I most wanted to establish from the code.

The answer is **less than I had hoped, although it has a legitimate role**.

In the mibz2 example, the two drafts contain essentially the same rhetorical construction.

> …pack the entry into 32 bits, so each hop writes a whole word.

> …pack the entry into 32 bits, so more entries fit in cache.

The discourse parser can give both a causal-result relation. Only the domain knowledge distinguishes the correct one.

I ran the project's [executable banana demonstration](https://github.com/qu-reeds/dens/blob/master/cases/mibz2-post9/witness.py).

| Representation | Hops | Bytes per entry | Output |
|---|---:|---:|---|
| Ordinary walk | 33 | — | Same block |
| Two separate arrays | 6 | 8 | Same block |
| Packed integer | 6 | 4 | Same block |

Packing changes the space occupied. The shortcut is responsible for being able to write the whole word in one hop.

This is a good counterfactual test. Change the allegedly causal feature and observe which properties survive.

I would write the explanation something like this:

> From row 14, the ordinary walk takes nine steps to reach row 2. We store the destination and a code for all nine bytes along the way, so one hop writes the whole word. Packing the pair into 32 bits lets twice as many entries fit in the same space.

The two mechanisms are now independently intelligible.

### An experiment on the parser's contribution

I took the published post and changed its eRST label for *so* from `causal-result` to `purpose-goal`, keeping the underlying mapping fixed.

| Result | Original | Modified |
|---|---|---|
| Discourse structure validation | Pass | Pass |
| Audit verdict | Warranted | Mistyped |
| Reader-state timeline | Identical | Identical |

I also tried replacing the primary relation labels with neutral sequence labels across the seven cases I examined, preserving their spans and maps. The reader-state timelines remained identical.

This follows from the implementation of [disclosure and evaluation](https://github.com/qu-reeds/dens/blob/master/src/dens/disclose.py).

The eRST structure determines some disclosure positions and constrains the rhetorical audit. The actual inferential content comes from the separately supplied semantic mapping.

So at present, the architecture is approximately:

```mermaid
flowchart TD
    A["Prose"] --> B["eRST interpretation"]
    A --> C["Semantic interpretation"]
    D["Domain evidence"] --> E["Knowledge graph"]
    B --> F["Correspondence map"]
    C --> F
    E --> F
    B --> G["Rhetorical audit"]
    F --> G
    F --> H["Reader-state calculation"]
    E --> H
    I["Audience and questions"] --> H
```

The step that would most interest me as a research contribution is how much of that correspondence map can be systematically inferred, constrained and challenged using the discourse structure.

At the moment, much of it has been provided by an LLM annotator.

The project's own [parser evaluation](https://github.com/qu-reeds/dens/blob/master/docs/PARSERS.md) is also candid about secondary eRST edges. Between the two annotators, none of the secondary edges they identified matched.

That is especially relevant because those extra connections seem particularly promising for your hypothesis.

# 5. Is it doing anything intelligent, or is the intelligence in the annotations?

Some of both.

Here is my assessment.

| Capability | Assessment |
|---|---|
| Distinguishing a false causal connection between two true statements | **Strong.** Particularly when backed by executable counterexamples. |
| Recognising that a known fact has acquired an explanation | **Strong.** Already demonstrable in Python. |
| Finding missing premises relative to a supplied domain model | **Useful.** A concrete mechanism for editorial feedback. |
| Showing how earlier observations become intelligible later | **Promising.** The documentary examples give this substance. |
| Discovering interesting new explanations | **Weak.** The possibilities largely have to be supplied beforehand. |
| Predicting what a reader actually understands | **Unestablished.** |
| Evaluating the quality of unfamiliar prose automatically | **Very limited.** |
| Generating genuinely better writing | **Unproven.** |

There is a very substantial difference between these two achievements:

1. Given a detailed account of what an explanation ought to establish, checking whether a particular rendering covers it.
2. Discovering what would make an explanation unusually illuminating in the first place.

The current instrument has made respectable progress on the first.

Your research ambition encompasses the second.

## A particularly important weakness in the reader model

The Python implementation effectively keeps adding disclosed claims and rules, and computing the forward consequences of what is available.

It has a form of perfect memory.

Once something has been supplied, it remains available. If premises are separated by fifty paragraphs, the inference engine can still combine them. Shuffling changes when conclusions become available, but ultimately preserves the available material.

That is an entirely reasonable starting implementation.

However, a great deal of writing consists precisely in managing what is **accessible**, even when the reader technically possesses all the information required.

Consider:

- A definition introduced forty pages ago.
- A definition repeated immediately before its application.
- A familiar example recalled at the moment of application.
- A new analogy that makes the definition's relevance apparent.
- An explanation that requires the reader to mentally substitute three definitions into one another.

These may all lead to the same logical closure. They can make very different demands of a reader.

This is where your analogy with programming and memory becomes particularly interesting to me.

You might think of the distinction between having a value somewhere in memory and having the right representation of it immediately available to perform an operation.

There is a lot of research potential in that distinction.

# 6. What should we make of the Lean results?

Taking the subsequent Codex summary at face value, there are three separate results here.

### The positive explanatory enrichment theorem

This is the one I care about most.

Suppose a reader already accepts \(P\). Let \(A\) denote accepted propositions and \(E(P)\) the accessible explanations of \(P\).

The intended result is that a passage can produce:

\[
A' = A
\]

\[
E(P) \subsetneq E'(P)
\]

while the truth of \(P\) remains unchanged.

That is a worthwhile formal distinction. It prevents the theory from collapsing into simple information accumulation.

The real question for the Lean implementation is **what qualifies as a distinct explanatory witness**.

If I can manufacture ten nominally different witnesses by paraphrasing the same reason, the formal result is easy to achieve and rather empty.

If the witnesses enable genuinely different counterfactuals, reveal different dependencies, or explain previously unrelated observations, the result becomes much more substantial.

I would want to inspect that aspect of the bundle especially closely.

### The quantale result

That arbitrary binary transition relations form a unital quantale under relational composition and union is a standard mathematical construction. Your [original mathematical journal entry](https://github.com/qu-reeds/dens/blob/master/journal/2026-12-30-inferential-effects.md) already identifies it.

It is useful infrastructure. It doesn't constitute a discovery about explanatory writing.

### The left regular band result

This is potentially more informative.

A left regular band satisfies, among other things,

\[
xx=x
\]

\[
xyx=xy
\]

Intuitively, in a cumulative disclosure model, repeating something already disclosed contributes nothing additional, even if other material has intervened.

That is a desirable property for resisting vacuous padding.

It is also an extremely interesting limitation for writing.

Sometimes the repetition of an earlier assertion, after an intervening explanation, is precisely what makes its significance apparent.

A documentary can open with a line, spend ten minutes showing you something, and then repeat the line verbatim to considerable effect.

If the reported law identifies those passages at the relevant semantic level, I would take that as evidence that the model is missing something important about accessibility, attention or reactivation.

The failed distributivity result could likewise be useful in identifying the limits of the representation. I would resist spending much more time on the algebra until the intended effects are more firmly established.

# 7. What the empirical results really show

There are a couple of genuinely encouraging findings in [the pilot](https://github.com/qu-reeds/dens/blob/master/docs/FINDINGS.md).

**The false “so” affected the experimental readers.** All three LLM readers given that draft reproduced the erroneous reason. None of the other nine did. It's a small experiment, but it suggests that the distinction is consequential.

**Counting connectives was uninformative.** Across 103 documentary sequences, the reported length-controlled rank correlation between explanation strength and explanatory connectives was −0.03. This is evidence against a superficial connective-counting approach, within the limitations of the annotations.

**The original conjecture about the documentaries was challenged.** The investigation expected more biochemical and evolutionary explanations than it found. That willingness to record a negative result is a good sign.

The construction experiment, however, gives me pause.

| Wend version | Words | Strictly answerable questions |
|---|---:|---:|
| Original | 310 | 3/10 |
| Constructed | 416 | 8/10 |
| Revised construction | 485 | 10/10 |

The final version is 56% longer.

Moreover, the writers knew what questions the model was going to ask. The independent reader experiment was already near ceiling with the original passage.

Consequently, **there is currently no evidence that the constructed prose is better writing**.

There is evidence that it covers more of the supplied explanatory specification explicitly. That's useful, but it is a different claim.

I would be distinctly unhappy if dens became an instrument that encouraged LLMs to write longer, more pedantic explanations in order to satisfy a checklist.

# 8. Where I think the real opportunity lies

I would make the next research objective much more specifically editorial.

Imagine giving dens a draft and receiving something like the following.

---

### Editorial finding — The skate nursery

**An earlier detail has unused explanatory potential.**

At 33:27, the current is introduced as a difficulty for the ascending mother. Your evidence also identifies oxygenation as a possible benefit of currents to developing eggs.

Revisiting the current after the egg is laid would:

- Give an earlier observation a second function.
- Connect the mother's journey to the requirements of the embryo.
- Introduce an alternative to the thermal explanation.
- Avoid implying that the reason for site selection is definitively established.

**Suggested insertion, 28 words**

> The current she fought on the way up may help her young. Long after she has gone, it could keep carrying oxygen to the egg.

**Confidence:** conditional. The mechanism is plausible but unconfirmed at this site.

---

That is something I would want in a writing environment.

It has noticed a compositional opportunity that has a reason behind it, can point to its provenance, and can be assessed in the context of the author's intentions.

And crucially, it makes the existing material do more work.

## Four things I would develop next

### A. Discover explanatory opportunities

Search the underlying knowledge graph for mechanisms that connect observations already present in the draft but currently disconnected in its disclosed interpretation.

Prioritise opportunities such as:

- One mechanism explaining several earlier details.
- A detail whose significance changes after a later disclosure.
- A distinction that makes apparently contradictory claims compatible.
- A counterfactual that separates two easily confused mechanisms.
- A general principle that makes several examples predictable.

The existing [missing-link machinery](https://github.com/qu-reeds/dens/blob/master/src/dens/measures.py#L51-L93) is a starting point, although presently it is driven by predefined questions.

### B. Model the cost of recovering an inference

A reader's ability to work something out should depend on more than reachability.

Investigate the effects of:

- Number of intermediate inferential steps.
- Distance since relevant premises were introduced.
- Number of simultaneously needed premises.
- Whether the text identifies which earlier information is relevant.
- Whether the connection requires a change of representation.
- Whether a previously introduced idea is brought back into focus.

These should begin as experimentally testable modelling choices. I wouldn't assign arbitrary weights and call the resulting sum cognitive effort.

### C. Test generalisation on questions the writer never sees

This is probably the single most important methodological improvement.

Take the Wend example.

Explain why including the publication year and month prevents collisions. Then ask an unseen question:

> Would using the publication month number alone still work if the dataset covered several years?

A reader who can give the January 2024 versus January 2025 counterexample has understood something transferable.

They have acquired a principle about what must distinguish two outputs.

The current question-set approach permits the writer to give away the answers. A hidden transfer test would provide much stronger evidence of explanatory success.

### D. Treat concision as a real constraint

Give a writing system 150 words and ask it to improve a 150-word explanation.

Allow replacement, restructuring, compression and removal.

Compare:

1. The original.
2. An ordinary LLM rewrite.
3. A rewrite guided by eRST alone.
4. A rewrite guided by the full inferential model.

Have independent readers answer previously unseen questions, explain mechanisms, distinguish alternatives and make predictions.

This would tell you whether all the additional machinery earns its keep.

# My overall judgement

I think the project has uncovered a good research object.

The distinction between **the structure of a text, the structure of the subject matter, and the structure made accessible to a reader** is worth pursuing. The examples demonstrate that these can come apart in ways which matter to writers.

The current work is strongest as an executable, evidence-grounded instrument for analysing explanations once someone has supplied the relevant interpretations.

It is weakest at discovering what is worth explaining, estimating what a reader can recover unaided, and identifying the most economical way to make something illuminating.

I would now concentrate the research on a question that I think captures your original intuition particularly well:

> **Given what the reader has already encountered, what is the smallest change to this passage that would allow them to see the most consequential new connections for themselves?**

If dens can start answering that question convincingly, especially on drafts whose authors never anticipated the particular improvement it suggests, then I think you will have something genuinely valuable for writing.
