---
name: write-blog-post
description: Use when writing or revising a post for the dens blog (docs/site/blog/), before publish-page. It covers the writing itself: the author's intended trajectory, the opening, the argument, the reader's questions, evidence, figures and the house style.
---

# Writing a blog post

`publish-page` checks how a post renders. This skill is about the text. It is adapted from [lmmx/mibz2's
skill](https://github.com/lmmx/mibz2/blob/b3edc8b8/.claude/skills/write-blog-post/SKILL.md), which draws its rules from Louis's edits to
that blog's posts and from the simulated-reader protocol of [exegenius](https://github.com/lmmx/exegenius). The evidence for each rule is
there.

[compose-with-dens](../compose-with-dens/SKILL.md) comes first when the essay rests on dens's own research: it makes the
trajectory explicit and tests its links. A short post can start here. When you revise a post that has a tagged draft, edit that draft and
run `dens verify` first, so that the check on its arrows costs one command.

## The trajectory is the specification

Good explanatory writing begins with an authorial intention, usually an outline such as A → B → C → D. The points are not topics to
cover. The value is in the arrows: why A leads to B, how B makes C intelligible, and how D changes the significance of what came
before. Draft to that.

- **The author decides what is worth saying. You help to articulate it.** Take the trajectory from the author's outline, notes or
  conversation, and keep its order and emphasis. When the evidence won't bear an arrow, say so and offer the nearest one that it will.
- **Write the arrow before the points.** For each step, write one sentence saying what the reader now has that makes the next point
  follow, matter or become askable. If the only join you can write is "also" or "next", the step isn't ready.
- **Two failures to refuse.** One is a set of findings, each well summarised, that would read the same in any order. The other is a
  list of headings with prose generated under each.
- **Later points may work backwards.** A detail that seemed incidental can turn out to be the reason. Plan the setup and the return
  together, and make the return explicit enough to recognise.
- **Don't make every sentence maximally explicit.** A delayed explanation, a callback or a step left to the reader is often the
  best part of an essay. A delay works when the reader knows a question is open and the answer comes.
- **Revision and compression keep the trajectory.** Before cutting, mark the sentences that hold the arrows. Cut detail, examples and
  side points first. Afterwards, read only the first and last sentences of each section and check that the arrows are still there.

**The test:** swap two sections. If nothing breaks, there was no trajectory between them.

## Is it an essay yet?

An essay makes one argument for a reader outside the project. State its news in a plain sentence that such a reader would care about.
Conjectures in progress, accounts of how the work was organised and lone negative results belong in the
[journal](../../../journal/README.md). A negative result enters an essay where it changes the argument.

## The workflow

1. **Plan:** the trajectory, the target claim, the reader and the questions below, in the essay's `README.md` under `cases/` or in a
   scratch file. Read all of the source material before deciding what to drop.
2. **Draft** to the trajectory from [the template](../../../docs/blog-template.md).
3. **Read as a stranger.** Give a fresh session the rendered text and the reader's description and nothing else. Ask it the questions,
   where it got stuck, and why each section follows from the last. Its answers to the last are the test of the arrows.
4. **Check every fact** against its source.
5. **Revise by restructuring.** A rewrite has at most a quarter more words than what it replaces.
6. **Finish** with `register`, `link-and-gloss` and `publish-page`.

One pass is enough to publish. Improve a live post in small pull requests.

### The target claim

One sentence says what the post establishes. It becomes the dek and the description, and the opening states it in full.

### The reader

Name one reader and what they know. For most posts, that is a curious person who writes or reads carefully, has never heard of
discourse trees, and has not read this repository.

### The questions

Write three to six questions that a reader should be able to answer afterwards. Include *why* (one for each arrow), a *limit*, and a
*transfer* question about a case the post doesn't discuss. Keep one back and don't revise against it.

### Where a reader gets stuck

| The reader says | The fix |
| --- | --- |
| "I don't know that term" | define it at first use, or link it there |
| "Is that measured, modelled or assumed?" | give its status |
| "I can't see why this follows" | give the step |
| "I followed the steps but not why they lead there" | say what the step is for: this is a missing arrow |
| "I can't connect it to anything" | an intuition or a small worked example |

Give what this reader needs next, and no more. Two failures sit either side. In **fragmentation**, the chain is spread over sections
and no sentence states it. In **collapse**, everything is spelled out and nothing stands out.

## Title and dek

- **The title names the finding or idea** in words that make sense before reading the post. It is a phrase, and the dek is the
  statement. No slogan, teaser question, codename or list of three things. The test is whether you would put it unchanged in front of a
  researcher in the field.
- **The dek is one polished sentence** of 16 to 28 words that gives the news. It has at most one internal break and two figures, and
  no procedure or apology. [check_prose.py](../../../docs/scripts/check_prose.py) enforces this. It should give some pleasure, which comes from
  the finding told with assurance and not from a joke.
- **It fails** as a pile of clauses, as a primer, or as something correct that nobody would enjoy.

## The opening

**Don't start in the middle of things.** Most failed drafts assume background all the way through: a term from the journal, a number
with no total, a figure with unexplained axes.

- The first paragraph says concretely what the title's subject is and why a reader should care. An example does this better than a
  definition: a real sentence whose "so" doesn't hold is a better start than a paragraph about discourse relations.
- State the claim and its scope early. A delayed reason is a device. A withheld subject is a fault.
- Settle in a sentence any question that the opening's own claims raise.
- Let the first section show the central idea working on something small.
- A follow-up post says what the earlier one established, and links it.

## The argument

- **Each section takes up what the last one left open.** Its heading asks the reader's next question or says what the section shows.
- **Structure by argument, not by source.** The order of the journal or of a paper isn't the essay's.
- **Show the thing, then name it.** Give the two clauses and the missing reason before the word *warrant*.
- **Work the small case first,** all the way through. Then scale it and say what changes.
- **A précis is not an explanation.** If a paragraph describes a procedure, could a reader do one step of it on a tiny input? If not,
  make it possible, or give only the outcome and its cause.
- **Unpack compressed sentences.** One idea to a sentence, in the order the reader needs them, with each case after its reason.
- **Say the key step out loud,** and what it was for.
- **Close on the argument.** Go back along the chain in a few sentences, say what it lets the reader see that they couldn't before, and
  what is still open. Don't end every post on the same kind of line.
- **Length:** 7 to 15 minutes at 250 words a minute. Detail off the line of argument goes to the journal or a case page.

## Claims and evidence

- **Keep three things apart:** what a text presents, what is so, and what a reader can reach. "The passage says *because*", "the cause is
  established" and "a reader can now work it out" are different claims with different evidence.
- **"Reader" is ambiguous here.** Say whether you mean a declared audience in the model, a language model answering questions, or a
  person. dens computes what a text offers. It doesn't measure comprehension.
- **Name each status:** measured, modelled, proved, conjectured. A theorem holds for its definitions. Say in plain words what those
  leave out.
- **Give counts, not impressions:** "three of three, against none of nine". Say how small a sample is and who the subjects were.
- **Put a prediction beside its outcome,** and report the runs that went the other way.
- **Agreement between sessions of one model** isn't agreement between people.
- **Where interpretations compete,** describe each as its holders would, and say what would decide between them.
- **Credit ideas** to their source at first mention, chatbot analyses included when the argument rests on one. That is research
  provenance. The post carries no AI byline or footer.
- **Drop any figure or quotation you can't trace.** Quotations are exact.
- **Blue Planet III:** describe scenes in your own words and never quote narration. A public case page has the structure to link to.

## Plain statement

Say what you mean. When a literal phrase is available, use it. "A dial worth turning" is "a parameter worth varying". Read the draft
once for these habits alone:

- a metaphor where a fact should be; "carries", "lands", "surfaces" or "load-bearing" for a plain verb;
- a negative set-up ("It isn't X. It's Y."), a colon that stages a reveal, a rhetorical question answered at once, an aphorism to close;
- an abstract noun doing the work of a person or a thing;
- hype, filler and accounts of our own process;
- bullets for an explanation. They strip out the "because" and "so" that an essay on discourse is about.

A few more house rules:

- British spelling. "We" for the project's work, and "I" where Louis speaks for himself. Never "your".
- No internal shorthand: no claim IDs, case names, file names, commit hashes or pull request numbers in the prose. Say what the thing
  is, and put the reference in the link. The gate allows some code formatting for code that the reader is shown.
- One thing keeps one name throughout.
- At most about 15% of sentences over 25 words or heavy with breaks. `check_prose.py` lists the worst.

## Figures

**Use a figure when a structure, a comparison or a sequence would land faster than the paragraph describing it.** Look for a paragraph
that walks through a shape in words or lists four or more numbers. In an essay about inference, that is often the arrows.

- **Draw a real structure, never the post's headings in boxes.** The premises that meet at a conclusion, the link a draft left out, the
  point in a passage where an answer becomes available. If the figure could be rebuilt from the headings, it isn't one.
- **Explain causes.** The reader should see why one thing leads to another. An analogy may help if its parts map onto the real ones. Label
  the real ones, and say in the caption where the analogy stops.
- **Keep the kinds of edge distinct.** What the text says and what the world does need different marks and a key, as on the
  [case pages](../../../docs/site/cases.md). To show a whole annotation, link the case page and don't redraw it.
- **Compute what can be computed.** A figure of data or of a case is printed by `docs/scripts/figures_<post>.py` from the committed files,
  using the pieces in [figures.py](../../../docs/scripts/figures.py).
- **The caption says what to read from it,** and whether it is measured, modelled or an illustration. A lead-in says what it shows.

```html
<figure class="bf-fig">
<p class="bf-title">What the figure shows</p>
<svg viewBox="0 0 720 200" role="img" aria-label="The figure in a sentence">…</svg>
<figcaption>What to read from it, and whether it is measured or an illustration.</figcaption>
</figure>
```

Keep the `<svg>` on one line, 720 units wide, with few labels and none under 11px. Colours come only from the classes in
[blog.css](../../../docs/site/assets/stylesheets/blog.css), which have a value for each theme:

| Part | Classes |
| --- | --- |
| Text | `bf-ts` heading, `bf-t` label, `bf-t-strong` number, `bf-tm` note, `bf-t-green`, `bf-t-oxide` |
| Shapes | `bf-card`, `bf-cell`, `bf-card-hi` (the subject), `bf-card-open` (missing or not yet reachable), `bf-track`, `bf-bar`, `bf-bar-est` (modelled) |
| Lines | `bf-arrow`, `bf-arrow-hi`, `bf-arrow-open` (missing), `bf-axis`, `bf-rule`, and `bf-head`, `bf-head-hi`, `bf-head-open` for arrowheads |

**A process gets a stepper.** When the prose says that something becomes available, is delayed or is called back, let the reader step
through it. Each frame changes one thing and its sentence says what changed and why. Animate only what changed, with `fade` and `drawn`
from `figures.py`, and finish within 1.5 seconds. Every animation ends on the static drawing. The static summary is what a reader
without JavaScript sees, so it must stand alone.

```html
<figure class="bf-fig bf-stepper" markdown>
<p class="bf-title">What stepping through it shows</p>
<svg class="bf-step-svg" viewBox="0 0 720 200" role="img" aria-label="The whole process in a sentence" hidden></svg>
<p class="bf-step-text" aria-live="polite" hidden></p>
<div class="bf-step-controls" hidden><button type="button" class="bf-btn" data-act="prev">← Back</button><button type="button" class="bf-btn bf-step-main" data-act="play">Play</button><button type="button" class="bf-btn" data-act="next">Next →</button><input type="range" min="0" max="0" value="0" data-act="slider" aria-label="Step"></div>
<template class="bf-frame" data-text="What changed, and why."><svg>…</svg></template>
<template class="bf-frame" data-text="What changed next, and why."><svg>…</svg></template>
<div class="bf-step-static" markdown>

1. The same process in words, a step to a line.

</div>
<figcaption>What one press does, and what to look for.</figcaption>
</figure>
```

**A formal statement is shown and annotated,** not paraphrased into prose that keeps its vocabulary and loses its content. Each line
stands beside what it means in the running example. Check it against the Lean source or the paper, and link that in the caption.

```html
<figure class="bf-fig bf-formal" markdown>
<p class="bf-title">What the statement says</p>
<div class="bf-fstep" markdown>
<div class="bf-fbody" markdown>

$$P_r \subseteq S_i \;\Rightarrow\; c_r \in S_{i+1}$$

</div>
<div class="bf-fnote bf-c-green" markdown>

Once the reader has every premise of a reason, they have its conclusion.

</div>
</div>
<figcaption>Where it comes from, and what it leaves out.</figcaption>
</figure>
```

Maths elsewhere is `$x$` inline and `$$…$$` displayed, so write money as `\$5`. **Tables** have a lead-in, units in the header and numbers right-aligned. **Code**
is short, exact and linked at a pinned commit.

**Ornament belongs to one word or moment.** The fleuron link and the gloss are for asides (`link-and-gloss`). Leave out any device that
would look the same wherever you put it.

## The checklist

- [ ] Each arrow of the trajectory can be pointed at in the text, or is held back on purpose. Swapping two sections would break it.
- [ ] A fresh reader could say why each section follows, and answered the questions, the held-back one included.
- [ ] The title, dek and opening state the claim. The first paragraph can be followed by someone who knows nothing of dens.
- [ ] Every setup returns and every raised question is answered or left open in so many words.
- [ ] Every term is defined or linked at first use. No ID or internal name is in the prose.
- [ ] What a text presents, what is so and what a reader can reach are never run together. Each claim has its status and scope.
- [ ] Every number, quotation and link was checked against its source. Protected narration appears nowhere.
- [ ] Every figure shows a structure or a cause, and its caption says what kind of evidence it is.
- [ ] The plain-statement pass is done.
- [ ] After any cut for length, the arrows were checked again.
- [ ] The `post-record` block links the research behind the essay.
