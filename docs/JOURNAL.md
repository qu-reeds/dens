# Research journal

What the instrument establishes, what it can't yet, what was changed while building it, and which findings are worth
following. The results themselves are in [FINDINGS](FINDINGS.md).

## What it establishes

**The two graphs can be kept apart in practice, and it pays.** The clearest case is one word. Two drafts of a post have the
same shape and the same "so". One is false in the code and one is true, and only the comparison with a separately evidenced
graph shows which.

**The measures don't reward fluency, on the attacks tried.** On all twelve fully annotated texts, adding connectives,
repeating everything, or padding with true facts left every manifest measure where it was. Removing one load-bearing relation
lowered it wherever there was one to remove. Shuffling the units never changed what was available at the end. This is partly
true by design. The tests show that the design was carried out, not that the measures capture what a person means by density.

**It can say what is missing, and not only that something is.** For each open question it gives the smallest additions that would
answer it. That is the step from criticism to construction.

**The results on the technical texts don't depend on who annotated.** Swapping either annotator's discourse graph or map
leaves post 9's and Wend's conclusions unchanged.

**Its predictions track one kind of reader, on one text.** See the reader experiment in the findings.

## What it can't yet establish

- **Anything about people.** Every annotator and every experimental reader was a language model. The only human evidence is
  three objections Louis made while revising, and those were known before the questions were written.
- **That Wend's passage is slop, or why it felt like it.** The instrument finds something specific there, but no reader tested
  was troubled by it.
- **That density in this sense is what makes a reveal powerful.** It records when things become explicable. Nothing here links
  that to an experience.
- **Secondary edges.** The two annotators marked five between them and agreed on none. The layer is represented and
  validated, and no finding uses it.
- **That U is right.** One author wrote it. The reviewers found real errors in every U they read, and a third reader
  might find more. The skate case rests on one preprint that shares an author with the programme.
- **Comparison across subjects.** 8 of 10 questions on one text and 7 of 9 on another can't be compared, because the questions
  were written by the same person for different material. Versions of one text can be compared. So can perturbations of one text.
- **That tags are honest.** `verify` checks what a line claims to carry and can't read the line.

## Log

Changes after the predictions were frozen, in order, and what was known at the time.

1. **"Why" questions can have a relation as their goal.** At first a question was answered by reaching a claim, so a reader who
   was told *that* something is so counted as knowing *why*. Changed while building the Wend graph, before any map.
2. **What each eRST label can be made good by** (`PRESENTS`) was widened: causal labels accept motives and histories, and evidence
   relations accept entailments and causes. Decided from the definitions before any measure had been seen, and applied before
   the first profile was run.
3. **The gap pass.** Planning the maps showed that the texts present links the graphs had nothing for. They were added once, and
   listed in each `U.json`. The reviewers were already at work on the earlier version, which was a mistake of procedure. Their
   agreement is scored only on what both versions held.
4. **The test for `implies` was tightened** after the first maps: the text has to bring the reader to it. The reader experiment
   then gave some evidence *against* this. Readers of drafts that never mention the hop could still explain it, as the
   reviewer's looser map said they would. The tighter test was kept because a human reader, Louis, failed to follow a word both
   maps credit as implied. The right strictness depends on the reader, so both readings are always reported.
5. **One revision of U after review.** Listed under `review_pass` in each file, with what was left alone. The most
   consequential: the skate graph had confused the summit's ordinary water with the vents' (below).
6. **The answer key** was corrected on three questions after the readers had answered and before anyone graded: a second
   documented reason for packing became acceptable, one answer had overstated a proof, and one false *link* was
   added to the wrong beliefs, because it leads to a true conclusion and so nothing had caught it.
7. **The parser evaluation was wrong at first.** Two Reddit documents were scored, and GUM's public release replaces their words with
   underscores. Without them the parser's full score goes from .49 to .52.
8. **A robustness check was wrong at first.** It matched the two annotators' edges by id, which mean different things in different
   graphs, and gave Wend a false link it doesn't have. Edges are now matched by what they join.
9. **A note paraphrased the narration too closely** and was caught by the leak check, in a code comment. `publish` now also
   withholds any annotation that shares four consecutive words with its text.

## Errors of the first graphs, as the reviewers found them

The commonest fault by far was **a reason hidden inside a claim**: "the pickup month isn't fixed by the question, so the files may
share it" was recorded as one fact. Whatever is inside a claim can't be found missing. The second was **a graph in which nothing
could be wrong**, which makes any text look honest. Both are now in the guidelines.
