# Annotation runbook

For everything a program cannot yet do reliably. Each stage is one packet handed to one annotator (a
person, or a language model in a fresh session), and one JSON file handed back, which the validator
accepts or refuses.

| Stage | Packet | Annotator sees | Returns | Checked by |
|---|---|---|---|---|
| 1. Discourse | [discourse.md](discourse.md) | the numbered text only | `D.<name>.json` | `dens check-d` |
| 2. Ground | [ground.md](ground.md) | sources, code, papers, and a bare list of what the text asserts; not D | `U.json`, `Q.json` | `dens validate` |
| 3. Map | [map.md](map.md) | text, D, U, Q, audience | `M.a.json` | `dens validate` |
| 4. Gap pass | below | D, M and U | additions to `U.json` | `dens validate` |
| 5. Review | [review.md](review.md) | text, D, U, Q, audience; not M | `M.b.json` | `dens validate`, `dens agree-m` |
| 6. Adjudicate | below | both versions and the disagreements | final `D.json`, `M.json` | `dens validate` |

A case is a folder: `edus.txt` (one unit a line, see `dens units --help`), `case.json` (its units and where they
come from), `audience.json`, `U.json`, `Q.json`, the annotators' files, and the final `D.json` and `M.json`. A folder of
versions of one text may keep one shared `U.json`, `Q.json` and `audience.json` beside them. `case.json` also takes `title`,
`situation` (what an annotator is told about where the text appeared) and `source`: the file, its commit, and the lines or
message. A `witness.py` that runs the code or recomputes the figures behind U is the best evidence there is. Its output goes in
`witness.json`, with a `checks` object of true-or-false results that the tests read.

**Cutting the text.** One clause is one unit. A phrase with no verb of its own ("with short runs", "in 2024") stays with its
clause. A reported clause, a relative clause and a purpose clause are units. Cut all versions of a text by the same rule. Link
verdicts don't depend on the cut, since a link inside a unit counts as well; the figures per unit do.

**With one annotator**, copy `D.a.json` to `D.json` before the map, and `M.a.json` to `M.json` after it, and say so. Anyone who does
more than one stage has seen what the later stages are meant to be blind to. Record it: `"annotator": "a, who also wrote U"`.

```bash
dens packet discourse cases/wend-catch > work/wend.D.md     # give this to annotators a and b, separately
dens check-d cases/wend-catch work/D.a.json                 # each repairs their own file until it passes
dens agree work/D.a.json work/D.b.json                      # report this before anyone adjudicates
```

Edge ids belong to one graph. When a map is finished, record the graph it was written against: `dens bind CASE` for `M.json`, and
`dens bind CASE --annotator b --graph D.json` for an annotator's file. `dens validate` then refuses the map if that graph changes. To move it to the
changed graph, re-read the entries on the edges that changed and run `dens bind CASE --rebind --accept EDGE …`.

## Rules that hold at every stage

1. **Two annotators for D, working apart.** Neither sees the other's file, U, the hypothesis, or which
   text is meant to be the good one. Agreement is computed on what they first submit.
2. **Discourse and world stay apart.** D records what the wording and order present. U records what is so.
   A reviewer who wants to change D because the biology or the code says otherwise is at the wrong stage.
3. **Never record a verdict you can compute.** Whether a link is warranted follows from U's status and
   type. The annotator records only which U element a link corresponds to.
4. **Disagreement is data.** Keep both files. Adjudicate by the guideline each reading rests on, write
   the reason in the final file's `notes`, and leave `alt` readings on anything still open.
5. **Say when you don't know.** `indeterminate` is an answer.
6. **Validation is not correctness.** It shows that a file is well formed and refers to things that exist.

## The gap pass

U is written from evidence and not from the text's reasoning, so the text will present links U has nothing for. After the map, and before
the review, go once through the inferential edges that map to nothing. For each, find the evidence and add the claim or
relation to U with its status. List what you added under `gap_pass` in `U.json` (`[]` if nothing). Change nothing else, and do it once:
U is not there to be fitted to the text. **Finish it before the review packets are made.** In the first pilot it was done
while the reviewers were working, and they had to be scored on an older U.

The reviewer also reports faults in U (`u_problems`). Take these in one revision, listed under `review_pass`, with the
ones you left alone. Keep the maps as they were first written (`M.a.json`, `M.b.json`), and report agreement on those.

## Adjudication

Run `dens agree --list`. For each disagreement take the first rule that decides it:

1. A connective present in the text decides between labels it can signal.
2. The guideline in `discourse.md` names one reading.
3. The more specific label wins only if the text supports the specific part.
4. Otherwise keep annotator a's primary label, and record annotator b's as `alt`.

Then run the measures under both annotators' graphs. A finding that holds under one of them only is
reported as such.

## Independence, honestly

Two sessions of one language model share their training. Their agreement is a check on the guidelines
and on carelessness; it is not the agreement of two people. Report it as model-to-model agreement.
