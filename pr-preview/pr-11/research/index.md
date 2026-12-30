# Research record

The project began with a question about reveals. What changes when a passage lets us connect several things we’ve already seen? The [instrument](<https://qu-reeds.github.io/dens/pr-preview/pr-11/model/index.md>) measures the connections on offer. The experience of a reveal remains an open question.

## Journal and proposals

- **29 December 2026** · [Manifest density](<https://github.com/qu-reeds/dens/blob/1dd1ecac65165e4e422fe72981a0424309122cc2/journal/2026-12-29-manifest-density.md>) preserves the originating brief, hypotheses and research plan.
- **30 December 2026** · [Inferential effects and “how true”](<https://github.com/qu-reeds/dens/blob/1dd1ecac65165e4e422fe72981a0424309122cc2/journal/2026-12-30-inferential-effects.md>) proposes a type-and-effect calculus. This is a research direction. The executable currently uses evidence statuses and forward closure.
- [Dated journal index](<https://github.com/qu-reeds/dens/blob/1dd1ecac65165e4e422fe72981a0424309122cc2/journal/README.md>) follows the evolving programme. The separate [pilot journal](<https://github.com/qu-reeds/dens/blob/1dd1ecac65165e4e422fe72981a0424309122cc2/docs/JOURNAL.md>) records implementation changes, reviewer corrections and unresolved questions.

## Evidence from the pilot

Read the [preregistration](<https://github.com/qu-reeds/dens/blob/1dd1ecac65165e4e422fe72981a0424309122cc2/docs/PREREGISTRATION.md>) alongside the [complete findings](<https://github.com/qu-reeds/dens/blob/1dd1ecac65165e4e422fe72981a0424309122cc2/docs/FINDINGS.md>). The [case guide](<https://qu-reeds.github.io/dens/pr-preview/pr-11/cases/index.md>) gives commands for inspecting individual results.

**A false reason travelled.** All three model readers shown post 9’s false “so” repeated the error. None of the other nine did. The annotators and experimental readers were language models. There has been no human annotation or reader trial. Shared training also limits what agreement between sessions can establish.

**A prediction failed.** On Wend the readers scored 1.83 out of 2 without the passage. That ceiling leaves the experiment unable to show whether the constructed version helps. The questions used to plan a passage also favour a construction evaluated against them.

**Surface counts missed explanations.** Across 103 documentary sequences the length-controlled rank correlation between causal connective count and explanation strength was ρ = −.03 (p = .77). This was an ordinal series study, distinct from the full case analyses. The skate reveal did not delay answers unusually far under random reordering.

**Annotations matter.** Reviewers found errors in the grounded accounts. Across fifteen texts the annotators agreed on no secondary edges. No finding depends on those edges. Scores for unrelated topics with different questions cannot be ranked as if they shared a scale.

## Methods and replication

| Resource | What to use it for |
| --- | --- |
| [Technical methodology](<https://github.com/qu-reeds/dens/blob/1dd1ecac65165e4e422fe72981a0424309122cc2/docs/METHODOLOGY.md>) | Layer definitions, correspondence rules, measures and stress tests |
| [Annotation runbook](<https://github.com/qu-reeds/dens/blob/1dd1ecac65165e4e422fe72981a0424309122cc2/runbook/README.md>) | Blinding, individual prompts, gap pass, review and adjudication |
| [Parser evaluation](<https://github.com/qu-reeds/dens/blob/1dd1ecac65165e4e422fe72981a0424309122cc2/docs/PARSERS.md>) | Why automatic drafts still need review. The best tested parser scored .52 on full labelled structure given correct segmentation. |
| [Replication instructions](<https://github.com/qu-reeds/dens/blob/1dd1ecac65165e4e422fe72981a0424309122cc2/docs/EXTENDING.md#rerun-the-experiments>) | External dependencies, source checkouts and witnesses |

Essays written for a general reader are on the [blog](<https://qu-reeds.github.io/dens/pr-preview/pr-11/blog/index.md>). They argue from this record and link back to it.

Explore the [experiments](<https://github.com/qu-reeds/dens/tree/1dd1ecac65165e4e422fe72981a0424309122cc2/experiments>) by question. The [parser](<https://github.com/qu-reeds/dens/tree/1dd1ecac65165e4e422fe72981a0424309122cc2/experiments/parser_eval>) and [connective](<https://github.com/qu-reeds/dens/tree/1dd1ecac65165e4e422fe72981a0424309122cc2/experiments/signals_eval>) evaluations use GUM. The [series analysis](<https://github.com/qu-reeds/dens/tree/1dd1ecac65165e4e422fe72981a0424309122cc2/experiments/series>) needs protected sources. The [robustness checks](<https://github.com/qu-reeds/dens/tree/1dd1ecac65165e4e422fe72981a0424309122cc2/experiments/pilot>), [blinded readers](<https://github.com/qu-reeds/dens/tree/1dd1ecac65165e4e422fe72981a0424309122cc2/experiments/readers>) and [construction drafts](<https://github.com/qu-reeds/dens/tree/1dd1ecac65165e4e422fe72981a0424309122cc2/experiments/construct>) address different limits of the pilot.
