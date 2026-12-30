# What a portable artifact must keep: maps, graphs and engines

These are requirements for the portable explanation artifact, found while reviewing and merging the research engines. **Section 1 is
implemented** by [`dens.binding`](../src/dens/binding.py), in `dens project`, `dens pipeline` and `dens bind`
([how](ARTIFACT-SPEC.md#26-graph-bindings)). In section 2, only `closure.v1` and `scoped-witness.v1` are registered so far.

## 1. A map is bound to one exact graph

A map entry (M) can point at a discourse edge (D) by its local id, such as `r32`. Two annotators number their edges independently. The same id then
names different edges, and a check that the id *exists* passes.

**This has happened.** In `wend-catch`, entry `m23` maps edge `r32` to `R_needs`:

| Graph | What `r32` is |
|---|---|
| `D.json`, which `M.json` was written against | `explanation-evidence`, unit 34 supported by units 35–37 |
| `D.b.json`, the second annotator's | `purpose-goal`, unit 31 with unit 32 |

All nine edge references in `M.json` resolve in `D.b.json`. **None names the same edge.** The focus research first paired the two by mistake and
[measured disagreement that wasn't there](../journal/2026-12-30-focus-retrieval.md#retained-failed-assumptions-and-counterexamples): 11 of 20 settings, against 0 of 20 once corrected.

At `951b1407`, `validate_project` reports no problem when `D.b` replaces the primary graph under the same primary map. `dens audit cases/wend-catch --annotator b`
read `D.b.json` with `M.json` in the same way, and called `r32` mistyped. Both now refuse.

### Requirements

1. **Record the binding.** Every map, primary or draft, stores the digest of the exact graph it was written against.
2. **Refuse a mismatch.** Validation and analysis both fail when the digest differs, even if every id resolves. The error names the map and both digests.
3. **Don't assume.** A map with edge references and no binding is unbound, and validation fails for a complete
   or adjudicated map. A draft may stay unbound if it says so, and can't be analysed until it is bound.
4. **Rebind only on purpose.** Migration takes the binding from the graph file the map belongs with. For an annotator's map that
   can't be read off the file names (below), so where the candidates differ it needs a recorded digest. Editing, replacing or adjudicating a graph never
   refreshes it. Moving a map to a new revision is its own step, checks each edge's label and spans, and leaves a provenance record.
5. **Say what the digest covers.** The fixture hashes the case's graph file, notes included, so editing a note also unbinds a map. An artifact that stores
   graphs in another form has other digests. Migration then checks the file's digest first, and binds the map to the digest of the converted graph.
   Spans count units by position, so a change to the segmentation needs its own check.
6. **Keep a comparison graph separate.** An engine may read a second graph, as `cost_D` does for retrieval costs, while the map stays
   on its own. The receipt records both digests and their roles.

### Acceptance fixture

[wend-map-graph-binding.json](../tests/fixtures/wend-map-graph-binding.json) holds the three graph digests and how they are computed, the pairs to accept (`M`, `M.a` and
`M.b`, each with `D`) and the pairs to refuse (`M` and `M.b`, each with `D.b`). An implementation passes when it:

- accepts all three proper pairs, and refuses the others **because of the binding** and not a missing id;
- still refuses it after a migration, export and re-import;
- refuses `M` with `D` after any single label or span in `D` changes.

**The first version of this fixture was wrong.** It paired `M.b` with `D.b` by their names. `M.b`'s entry `m28` maps `r32` to `R_needs`,
and its note gives units 35–37 as the reason for 34. That is `D`'s `r32` and not `D.b`'s. Its nine edges fit `D.b` no better than `M`'s do.
The [runbook](../runbook/README.md) gives reviewers `D.json`. But the callback cases of the focus research have an `M.b` that was written against
`D.b`, so neither rule holds everywhere ([what that affects](../journal/2026-12-30-graph-binding.md)).

[The tests](../tests/test_graph_binding.py) keep the fixture true to the committed files, and hold the artifact, the pipeline and case folders to it.

## 2. The engines stay separate

Three engines are on `master`: [scoped witnesses, witness premises and bounded focus](../formal/README.md#two-extensions-that-dont-share-an-algebra).

- Register each under its own id and version, and name it in every receipt. Don't choose one silently or merge their results into a score.
- **Don't simplify a schedule before evaluation.** Dropping a repeated disclosure is safe in the first two engines and changes the answer under bounded focus.
- Bounded focus depends on settings: model, capacity, retrieval budget, rounds per unit and the graph used for costs. A receipt needs all of them.
- A witness requirement belongs to the engine that reads it. An engine that can't honour one should say so and not ignore it.
