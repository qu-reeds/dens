Claim: Keeping the example behind a verdict lets a writer show why it holds and choose when to give the reason.\
A → B  The missing step in Wend raises a question of timing. What would it look like to supply a reason late, when several observations await it? The contrast is editorial. T_site / q_site tests the film-side explanation.\
B → C  The current has two possible roles. Keeping the observation separate from the proposed explanation gives the writer a choice of what to connect. T_oxy / q_current.\
C → D  Manipulating an example can change what it distinguishes. To check a rewrite against that choice we need an explicit account of what each fault leaves behind. R_origin / q_origin.\
D ⇒ A  Hold the pickup month fixed and change the source. The lost example explains the opening verdict and suggests a test of a new name. R_same / q_collision.\
Held back on purpose: A reports the verdict and the shape of the example. D works out exactly when the paths agree. B introduces the scale of prior use before the possible thermal reason. D lets count and date fail before disclosing the surviving source in the two-row experiment.

## Evidence and questions before drafting

- A and D use [the audited tutorial passage](../wend-catch/), the run on 0.6.1, and [the public findings](../../docs/FINDINGS.md) §3 as the source reading. The extract takes the argument from “It asks” to the end of §3, omitting formatting and the two bold summaries. The full result is checked separately below.
- B uses [public skate annotations](../bp3-e05-skate/), [findings](../../docs/FINDINGS.md) §4 and [checked effects](../../journal/2026-12-30-checked-effects.md) §5. The only documentary inputs here are public research records. No transcript, shots or private packets. U retains relevant subsets of both public cases with original IDs. Redacted glosses are independently described from the findings.
- C draws on the [brief](../../journal/2026-12-29-manifest-density.md) §§2–5, the [significance of a known fact](../../journal/2026-12-30-inferential-effects.md) and the [workbench](../../journal/2026-12-30-chatgpt-explanation-workbench/). D distinguishes that demonstration from the [versioned project](../../journal/2026-12-30-explanation-artifact.md) and [binding](../../journal/2026-12-30-graph-binding.md).
- Limit and transfer are in Q. Keep this further question out of the plan and draft. If two suppliers send a file for the same publication month, is the repair still sufficient? What else would work?

## What the checks changed

The design and the two taxi examples came from the outline and the workbench. The checks changed how they were told.

1. The source here is the *diagnosis* of Wend, not the tutorial. S2 marked the freedom of the pickup months as implied (m5). The collision answer disappears under strict reading. The direct plan required that freedom, and the [first verification](receipts/before.json) caught its absence even though the draft had a real shared date. The return now explicitly contrasts the constraint on sources with the free pickup months. A possible equality in a query and an actual overlap in the data do different work.
2. The same verification left the warehouse transfer question open. The draft gave one successful filename. It now tries the pickup month as a filename, shows why it fails, and states what must vary. The warehouse example itself stays out. Compare [before](v1/before.dens.md), [after](v1/draft.dens.md) and [the clean check](receipts/verified.json). The initial connective warning on “Given” concerned a hypothetical change of order. I recast it without asserting a causal relation.
3. The direct plan put the origin before the tie. I reversed these to let count and date both fail first. I took the observation and question from the reveal plan but kept the full path argument until the return. The alternative schedule moves only e135–146 to follow e20. This is a timing test on the existing map, not a recommended rearrangement of the sentences.

The oxygen proposal belongs after the incubation estimate so its earlier mention does not disclose the egg. Leave out the survival hypothesis, which needs separate evidence, and the unrelated rerun problem. Keep replacement versus append to separate sharing a path from losing data. The workbench searches these inputs under specified rules. General discovery is proposed. The failures of two checks on the initial draft are not evidence of better comprehension.

## Reading procedure

The composing session selected evidence, adapted U, wrote Q, drafted, tagged and segmented. S1 made the source discourse graph and S2 mapped it. E1 read the rendered essay body and gave the [single prose-only response](receipts/reading.md), including the withheld supplier question. E2 mapped that graph. These are distinct, anonymous packet sessions, none involved in grounding or drafting. The rendered reading includes headings, glosses and the static exhibit, excluding site furniture, title, deck, byline and closing links. The two remaining connective hints concern a location in e58 and a condition within e149. No second round. The questions favour this essay and the short source has a different purpose.

## What survived

The [first map](receipts/comparison.json) preserved the collision answer and added the other five relative to the narrow findings extract. It also exposed two mismatches of relation type, one overstatement and an implicit limit. Keep those results. The [revision](receipts/edits.json) is the composing editor’s local amendment to E1 and E2, with the other entries inherited. The [page](../../docs/site/blog/2026-12-30-what-sometimes-leaves-out.md) corresponds to v3.

- **A → B, stated.** The question about a late answer introduces the ascent. In v2 the hedge applied to development before it applied to site choice. Now e58 qualifies site choice at the first opportunity (r51). Repeated use at e49 still precedes that possibility.
- **B → C, stated.** The current at e37 returns at e75 as a possible benefit. Moving it forward would disclose the egg. That editorial consequence is argued in prose, outside the oxygen relation itself.
- **C → D, stated.** The check depends on the supplied interpretation. In e131 the revision draws that limit explicitly (r117). The source labels settle the two-row puzzle in x1. The map treats the static exhibit as one unit, so it cannot test the individual clicks.
- **D ⇒ A, stated.** The first reading mapped two descriptions of means onto logical implications. I recast e33 as the consequence of selecting one field (s1), and e162–164 as the inference from the path rule and the stray trip (r151), removing an instruction to display the paths. The [strict timeline](receipts/v3-timeline.txt) puts the possible collision at e24 and its explanation at e144. Moving the reason forward [loses that delay](receipts/timing.json) without losing any final answer.
- The [final comparison](receipts/final.json) covers all six questions even without implied steps, under the declared audience, annotations and conditional threshold. It flags no mistyped, contradicted, unsupported or overstated links. Sixteen edges remain indeterminate in the [audit](receipts/v3-audit.txt), including the broader value of the method and the personal motivation. The ground graph is selective. The alternative explanations remain open. E1’s pause over the symbolic labels and the incubation baseline is recorded, not a measurement of readers.

## Replay from the repository root

Use dens at 34552ef or the checkout containing the essay. The verification of the earlier draft is expected to fail. No semantic calls are needed.

```sh
C=cases/what-sometimes-leaves-out
mkdir -p work
uv run --no-project -p 3.14 --with wend==0.6.1 "$C/witness.py" > work/witness.json
diff "$C/witness.json" work/witness.json
dens validate "$C"
dens plan "$C/source" --policy reveal --explain c_same
dens verify "$C/source" "$C/v1/before.dens.md" --planned
dens verify "$C/source" "$C/v1/draft.dens.md" --planned
dens plain "$C/v1/draft.dens.md" > work/v1.txt
dens audit "$C/v3"
dens project migrate "$C" --out work/essay.json
dens project update work/essay.json --ops "$C/objectives.json"
dens project update work/essay.json --ops "$C/early.json"
dens project compare work/essay.json source v2
dens project compare work/essay.json v2 v3
dens project compare work/essay.json source v3
dens project compare work/essay.json v3 v3 --schedule-b early
python docs/scripts/figures_sometimes.py
```
