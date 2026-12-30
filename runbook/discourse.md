# Stage 1: eRST discourse graph

You are annotating how a text presents its parts as related. Work only from the text below. Do not judge
whether what it says is true, good or useful, and do not look anything up.

Return one JSON object and nothing else in the file:

```json
{"relations": [
   {"id": "r1", "rel": "causal-cause", "nucleus": [1, 2], "satellite": [3, 3]},
   {"id": "r2", "rel": "joint-list", "parts": [[1, 3], [4, 4], [5, 6]]}],
 "secondary": [{"id": "s1", "rel": "causal-result", "source": [4, 4], "target": [2, 2]}],
 "signals": [{"id": "g1", "on": "r1", "type": "dm", "subtype": "dm", "edu": "e3", "text": "because"}],
 "notes": [{"on": "r1", "alt": "explanation-justify", "why": "could be read as grounds for the claim"}]}
```

Numbers are EDU positions (the number in square brackets), and `[4, 6]` means EDUs 4 to 6. The `edu` of a
signal is the EDU's id. Exhibits (code, output, pictures) are not EDUs: they are shown for context.

## Order of work

1. **Primary tree first, complete.** Every EDU belongs to exactly one tree. Join neighbours into spans,
   spans into larger spans, until one relation covers the whole text. Parts must be adjacent. A span may be
   used once.
2. **Signals** for each primary relation, where there are any.
3. **Secondary edges last**, and only between EDUs or spans the tree already has.

## Primary relations

The **nucleus** is the part the writer could not drop. Labels name what the *satellite* does for the nucleus,
from the writer's side. Choose from this list and no other.

| Label | The satellite… |
|---|---|
| `causal-cause` | is presented as what brought the nucleus about |
| `causal-result` | is presented as what the nucleus brought about |
| `explanation-evidence` | is given so that the reader believes the nucleus |
| `explanation-justify` | is given so that the reader accepts the writer's saying or doing the nucleus |
| `explanation-motivation` | is given so that the reader wants to do the nucleus |
| `purpose-goal` | is what the action in the nucleus is for |
| `purpose-attribute` | is what a noun in the nucleus is for ("a place to rest") |
| `mode-means` | is how the nucleus is brought about |
| `mode-manner` | is the way in which it happens |
| `contingency-condition` | is what the nucleus depends on ("if", "unless") |
| `context-background` | makes the nucleus easier to understand |
| `context-circumstance` | sets the time, place or situation of the nucleus |
| `elaboration-additional` | says more about the nucleus as a whole |
| `elaboration-attribute` | says more about one noun in the nucleus (relative clauses and the like) |
| `attribution-positive` | says who or what says, thinks or finds the nucleus |
| `attribution-negative` | says who does not |
| `adversative-concession` | is granted, though it seems at odds with the nucleus |
| `adversative-antithesis` | is rejected or played down in favour of the nucleus |
| `evaluation-comment` | gives the writer's assessment of the nucleus |
| `restatement-partial` | says part of the nucleus again |
| `topic-question` | is a question that the nucleus answers |
| `topic-solutionhood` | is a problem that the nucleus solves |
| `organization-heading` | is a heading or title |
| `organization-preparation` | gets the reader ready for the nucleus |
| `organization-phatic` | keeps contact, and carries no content |

With two or more equal `parts` instead of nucleus and satellite: `adversative-contrast`, `joint-list`,
`joint-sequence`, `joint-disjunction`, `joint-other`, `restatement-repetition`, and `same-unit` (one EDU
interrupted by another: join the interruption to its piece first, then join the pieces with `same-unit`).

### Where annotators part company

- **Cause or elaboration?** Use a causal label only if the *text* presents one thing as bringing about the
  other: a connective, a verb of causing, or an order and juxtaposition with no other reading. Knowing from
  elsewhere that one causes the other is not enough.
- **Cause or justify?** Cause is about things in the world. Justify is about why the writer may say it.
- **`so`** can mark a result, a purpose ("so that"), or a mere continuation. Ask which one the clause can be
  paraphrased as.
- **"So short that it's cheaper"**: `causal-result`, with the *that* part as satellite, unless that part is plainly the point.
- **Symbols and short forms** that join parts ("+", "vs", "→") count as connectives.
- **A question answered later**: `topic-question`, with the question as satellite of the whole answer.
- **`joint-other` or `joint-list`** is right when the text only puts things side by side. It is not a failure.
- **Same-sentence first.** Finish each sentence, then each paragraph or beat, then join those.

## Signals

| type | subtypes |
|---|---|
| `dm` | `dm` (a connective that marks the relation it is attached to) |
| `orphan` | `orphan` (a connective whose relation is not in the primary tree; only on a secondary edge) |
| `graphical` | `colon` `dash` `items_in_sequence` `layout` `parentheses` `question_mark` `quotation_marks` `semicolon` |
| `lexical` | `alternate_expression` `indicative_phrase` `indicative_word` |
| `morphological` | `mood` `tense` |
| `numerical` | `same_count` |
| `reference` | `comparative_reference` `demonstrative_reference` `personal_reference` `propositional_reference` |
| `semantic` | `antonymy` `attribution_source` `lexical_chain` `meronymy` `negation` `repetition` `synonymy` |
| `syntactic` | `causal_excess` ("so short that…") `infinitival_clause` `interrupted_matrix_clause` `modified_head` `nominal_modifier` `parallel_syntactic_construction` `past_participial_clause` `present_participial_clause` `relative_clause` `reported_speech` `subject_auxiliary_inversion` |

`text` must be copied exactly from the EDU. Every connective in the text should end up as a `dm` on a primary
relation or an `orphan` on a secondary edge.

## Secondary edges

An edge runs from `source`, the part that would be the satellite, to `target`, the part it bears on.

Add one only if all of these hold, and otherwise leave the relation out:

1. a connective that no primary relation accounts for (`orphan`), or an unambiguous syntactic form: reported
   speech, a relative clause, an infinitival or participial clause;
2. no other secondary edge already joins the same source to the same target;
3. source and target are different nodes;
4. both already exist in the primary tree.

A relation you can infer but that has no such signal does **not** go here. That is what the later stages are for.
Most short texts have none to a few.

## Before you hand it over

Run the validator and repair what it reports. In `notes`, record every place where you hesitated between two
labels, with the other one as `alt`.
