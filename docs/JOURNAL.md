# Research journal

What the instrument establishes, what it can't yet, what was changed while building it, and which findings are worth
following. The results themselves are in [FINDINGS](FINDINGS.md).

## What it establishes

**The two graphs can be kept apart in practice, and it pays.** The clearest case is one word. Two drafts of a post have the
same shape and the same "so". One is false in the code and one is true, and only the comparison with a separately evidenced
graph shows which.

**The measures don't reward fluency, on the attacks tried.** On all fifteen fully annotated texts, adding connectives,
repeating everything, or padding with true facts left every manifest measure where it was. Removing one load-bearing relation
lowered it wherever there was one to remove. Shuffling the units never changed what was available at the end. This is partly
true by design. The tests show that the design was carried out, not that the measures capture what a person means by density.

**It can say what is missing, and not only that something is.** For each open question it gives the smallest additions that would
answer it. That is the step from criticism to construction.

**The main results don't depend on who annotated.** Swapping either annotator's discourse graph or map leaves the conclusions on
post 9, post 14 and Wend unchanged. For the skate, what a viewer can infer holds and so does the number of overstated links; which
links they are does not.

**Someone new can run it.** A session with no part in building it took post 14 from raw drafts to results using only the
runbook, and found two misleading readings in the published text. It also found fifteen problems with the runbook and the tools,
one of them serious (log, 11).

**It can check its own constructions.** A blind reading of the constructed passage found seven tags that promised more than the prose
said. The revision fixed them, by a third annotator's reading.

**Its predictions track one kind of reader, on one text.** See the reader experiment in the findings.

## What it can't yet establish

- **Anything about people.** Every annotator and every experimental reader was a language model. The only human evidence is
  three objections Louis made while revising, and those were known before the questions were written.
- **That Wend's passage is slop, or why it felt like it.** The instrument finds something specific there, but no reader tested
  was troubled by it.
- **That density in this sense is what makes a reveal powerful.** It records when things become explicable. Nothing here links
  that to an experience.
- **Secondary edges.** Over fifteen texts, one annotator marked five and the other three, and none matched. The layer is represented
  and validated, and no finding uses it.
- **That U is right.** One author wrote it. The reviewers found real errors in every U they read, and a third reader
  might find more. The skate case rests on one preprint that shares an author with the programme.
- **Comparison across subjects.** 8 of 10 questions on one text and 7 of 9 on another can't be compared, because the questions
  were written by the same person for different material. Versions of one text can be compared. So can perturbations of one text.
- **That a constructed passage is better.** It is scored on the questions it was built to answer.
- **Unnoticed mistakes.** `misled` counts only the wrong beliefs someone thought to write into U.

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

10. **An expectation about order was wrong.** A first draft of the findings said that the skate sequence holds its answers back,
    because a 20-shuffle average came out slightly later. Over 1,000 shuffles 45% are later than the film, which is chance.
11. **A false link inside one unit was invisible.** Verdicts were read from D's edges only, so cutting a sentence in two could
    change the result. The held-out operator found this. Now every link the text states is counted, wherever it sits, and false
    links that are only implied are listed apart. What a reader can infer was unaffected. The skate's link counts, which had
    depended on the annotator (0 to 4 presented), became stable (4 or 5).
12. **Thirteen of the operator's fifteen problems were fixed**: among them how to cut a text, partial matches, wrong readings,
    questions shared between versions, and checking first maps. Not settled: whether a link that no word signals is `states` or
    `implies` (it moves the strict figures), how to record a text that leaves a true and a false reading in balance, and
    conditions on single claims.
13. **Post 14 was adjudicated under a rule written after its first map**: a wrong reading counts as implied only if this audience would take it more
    readily than the true one. It removed two false readings from the first annotator's map. The two that remain were found by both.

## Errors of the first graphs, as the reviewers found them

The commonest fault by far was **a reason hidden inside a claim**: "the pickup month isn't fixed by the question, so the files may
share it" was recorded as one fact. Whatever is inside a claim can't be found missing. The second was **a graph in which nothing
could be wrong**, which makes any text look honest. Both are now in the guidelines.

## What is worth following next

In rough order of what each would settle for its cost.

1. **Ten people, two posts.** Give people `v053` or the published post 9 and ask what packing is for. The effect was total in language models. If people don't show it,
   the instrument's central claim is in trouble. It needs one evening and no new tooling (`experiments/readers/`).
2. **The complaint about Wend, tested on someone who had it.** Take a reader who found the tutorial empty and ask them the ten questions, then ask where they felt it. The prediction: open questions
   in the overwriting half (`q_same`, `q_never`, `q_all`), few in the other.
3. **A result where a reason should be.** The specific fault in the Wend passage may be a general pattern in technical prose: a tool's output, then a paraphrase of the output,
   standing where the reason belongs. It should be easy to look for in other tutorials, and to count.
4. **One mechanism, many observations.** Is that what marks the strongest documentary reveals? Annotate the other eight strongest sequences and eight weak ones of the same length, by annotators who don't know which is which.
5. **Post 14's two misleading readings**, and the three slips in the alt text. These can be fixed whether or not the theory holds.
6. **Two human annotators on one post and one sequence.** It would show whether the agreement here is about the guidelines or about sharing a model.
7. **Planning that leaves things out.** The best explanation isn't the one that says everything. The planner needs a model of which step a given reader will take alone, and that needs (1) and (2).
