# Stage 3: correspondence (M)

Say where the text makes each thing in U available, and what each presented dependency corresponds to.

```json
{"map": [
  {"id": "m1", "at": ["e4"], "act": "states", "u": ["c_warm"]},
  {"id": "m2", "at": ["e2", "e5"], "act": "implies", "u": ["c_same"], "note": "the pronoun links them"},
  {"id": "m3", "edge": "r7", "act": "states", "u": ["R1"], "hedged": false},
  {"id": "m4", "edge": "r9", "act": "states", "u": [], "verdict": "organisational", "note": "…"}]}
```

- `at` lists every unit needed; the disclosure takes effect at the last of them. `edge` names a relation in D.
- **Acts.** `states`: the text says it. `exhibits`: a table, code, output or picture shows it. `implies`: the
  declared audience can recover it here without a new premise. `asks`: raised as a question. `omits`: relevant
  to a question and never available.

## Tests

1. **The `implies` test.** Write the missing sentence. If the audience would need a fact the text and the
   audience file do not contain, it is `omits`. If a careful reader could still miss it, it is `implies`,
   never `states`. The measures are computed with and without `implies`.
   *The text has to bring the reader to it.* A conclusion that could be proved from the page, but which nothing on the
   page raises, is `omits`. (Added after the first pilot, where this was the main disagreement: see the journal.)
   *For a wrong reading, ask more.* Record a false element as `implies` only if this audience would take it that way more
   readily than the true way, and quote in the note the words that lead there. A reading that is merely possible is not
   recorded.
2. **A partial match is still `states`** if the text would be false were the claim false. A dropped number, name or condition
   goes in the note. If dropping it makes the text say something wider that U holds as false, map that as well.
3. **A result is not its reason.** A text that states both ends of a dependency has not thereby disclosed the
   dependency. Map the claims, and map the relation only if the text joins them.
4. **Every inferential edge in D** (`causal-*`, `explanation-*`, `purpose-*`, `mode-means`, `contingency-*`,
   `topic-solutionhood`) needs an entry. Ask what it would commit a trusting reader to believing, and map it to
   the U relation that says that, *including one that is contradicted*. If it commits them to nothing about the
   subject, use `u: []` with `organisational`. If it commits them to something U has no element for, use
   `unsupported` when U's author looked for it and `indeterminate` when they did not, and say which.
5. **A relation can be disclosed with no edge in D**, by a layout, a table or a clause inside an EDU. Use `at`.
   It counts as a presented link like any other when the act is `states` or `exhibits`.
6. **`hedged`** on a relation that U holds as `modelled`, `conditional` or `hypothesis`: does the wording say that *the link* is
   uncertain or limited? A hedge on a figure inside it ("can take 29%") is not a hedge on the link.
7. Do not record a verdict on anything that maps to U. It is computed.
