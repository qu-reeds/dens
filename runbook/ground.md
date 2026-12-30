# Stage 2: what is so (U), and what to ask (Q)

Record what is established about the subject, from evidence. Work from papers, code, runs and proofs. You need to know *what*
the text asserts, so that each assertion can be checked. Leave aside *how* it argues, which is what the next stage compares with
your graph. The text under study is never evidence for its own claims.

```json
{"claims": [{"id": "c_warm", "gloss": "…", "kind": "observation", "status": "supported", "evidence": ["ev1"]}],
 "relations": [{"id": "R1", "type": "causes", "premises": ["c_warm"], "conclusion": "c_fast",
                "status": "modelled", "conditions": "…", "evidence": ["ev2"], "gloss": "…"}],
 "rivals": [{"id": "v1", "gloss": "another explanation", "excluded_by": [["c_x", "c_y"]]}],
 "evidence": [{"id": "ev1", "kind": "paper", "source": "…", "anchor": "…", "supports": "…", "limits": "…"}]}
```

1. **One claim, one proposition.** If half of it could be false, split it. Watch for "because", "so" and "that is why"
   inside a claim: that is a relation. This was the commonest fault in the first pilot. Mark as `"kind": "derived"` a
   claim the reader ought to work out and not merely be told.
2. **Relations are typed by what they do in the world**: `entails`, `evidences`, `causes`, `mechanism`,
   `history`, `constrains`, `enables`, `motivates`, `counterfactual`, `contrasts`, `cooccurs`. Do not use an
   eRST label.
3. **All joint premises.** If the conclusion needs two things together, list both. Test: remove one, and see
   whether the rest still carries it.
4. **Direction.** An arrow supports going from premises to conclusion. If the text reasons from an effect to
   its cause, that step is a separate `evidences` relation whose premises include what rules out the others.
5. **Status**: `verified` (run, proved or directly observed), `supported` (published or documented evidence),
   `modelled` (follows from a model with assumptions), `conditional` (holds under stated conditions; give
   them), `hypothesis` (proposed, not tested), `unsupported` (looked for, not found), `contradicted` (evidence
   against). Everything but `hypothesis` and `unsupported` needs evidence.
6. **Record what the text gets wrong** as a claim or relation that is `contradicted` or `unsupported`, so that
   the map can point at it. If nothing in U can be wrong, no text can be caught misleading. The measures can only find the
   mistakes you wrote down, so no `misled` answer means "none of these mistakes" and not "no mistakes".
7. **Rivals.** For each explanation, at least one live alternative and what would exclude it. If nothing in the
   evidence does, leave `excluded_by` empty.

## Questions

Write these from U and the audience's purpose, **before** the map exists, and do not change them after seeing
results. Cover: what follows from what (a relation id as `goal`), a changed case, a limit, and one thing you
expect the text to leave out. `wrong` lists claims or relations that would show the reader was misled; each must be
`unsupported` or `contradicted` in U. If a false link leads to something true, list the link itself. A goal can be a list
of alternatives, `[["R1", "R2"]]`, when more than one answer is right.

**Several versions of one text** share one set of questions, so draw them from what *all* the versions are about. When a revision
changes the subject, the totals mostly reflect your choice of questions. Compare versions question by question.

```json
{"questions": [{"id": "q1", "text": "…", "kind": "why|what|transfer|limit", "goal": ["R1"], "wrong": [], "answer": "…"}]}
```

An `audience.json` says what a reader is taken to know already: `{"id": "…", "description": "…", "claims": [],
"relations": []}`. Results are relative to it, so state it.
