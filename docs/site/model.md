---
description: "How discourse, evidence, the map and audience determine what follows at each unit."
---
# What follows from the text?

A false “because” still tells us how a writer is connecting two clauses. To ask whether the connection holds, dens keeps two graphs and an explicit map between them.

## Two graphs and a map

**D · Discourse.** [Enhanced Rhetorical Structure Theory](https://aclanthology.org/2025.cl-1.3/) represents the text as a primary tree over spans of elementary discourse units, additional secondary edges and signals such as “so”. Relations can connect a nucleus and satellite or several equally central parts. This layer records what the wording presents.

**U · Grounded account.** A directed hypergraph has claims as vertices. Each relation *r* takes a nonempty set of premises *Pᵣ* together to one conclusion *cᵣ*. A type such as `mechanism` or `evidences` specifies how. Evidence records identify the source, location, support and limits. A cause licenses a forward inference. Inferring it from an effect requires a separate evidential argument.

**M · Map.** An annotation connects units or a discourse edge to one or more elements of U. It records what the passage states, exhibits, implies, asks or omits. A connection takes effect at the last unit it needs. A link within one unit can count even without a D edge.

## Compute K(t)

Fix the audience’s prior claims and relations, and the questions Q. At position *t*, add everything stated, exhibited or implied through that unit to the prior. Call the resulting claims *Gₜ* and relations *Rₜ*. The strict reading excludes implications. For a chosen evidence threshold, discard inputs weaker than that threshold.

The claims available to the reader are the **least fixed point** of this rule.

<div class="formula" role="math" aria-label="Start with the given claims. At each step, add conclusions of available relations whose premises are all present.">
S₀ = Gₜ<br>
Sᵢ₊₁ = Sᵢ ∪ { cᵣ | r ∈ Rₜ, Pᵣ ⊆ Sᵢ }
</div>

Repeat until nothing changes. A cycle without a starting premise supplies nothing. A derivation is only as strong as its weakest premise or relation. If two paths reach a claim, keep the stronger derivation. The [closure implementation](https://github.com/qu-reeds/dens/blob/master/src/dens/ground.py) orders statuses from strongest to weakest.

1. verified
2. supported
3. modelled
4. conditional (default cutoff)
5. hypothesis
6. unsupported
7. contradicted

Together with the available relations, question states, explanations and surviving rivals, this gives **K(t)**, what the passage offers at that point. In the [lamp example](getting-started/index.md), the count alone is available at the first unit. At the second, the map adds the lamp and the mechanism. The reader can now answer why. Removing the mechanism leaves the observation intact.

## Test a question

A claim goal needs the claim in the closure. A relation goal needs the relation itself and **all** its premises. Each goal must pass, with any one member sufficient inside an alternatives list. A second closure admits even bad links to detect specified wrong beliefs.

| Goal met | Wrong belief available | Result |
| --- | --- | --- |
| Yes | No | Licensed |
| No | Yes | Misled |
| Yes | Yes | Conflicted |
| No | No | Open |

A disclosed outcome counts as explained when a qualifying explanatory relation and its premises account for it. If that happens later, the delay measures retrospective explanation. A rival remains live until all claims in at least one of its exclusion sets are available.

## Audit a connection

The [correspondence rules](https://github.com/qu-reeds/dens/blob/master/src/dens/inventory.py) compare the relation presented in D with the mapped type and status in U. A causal result backed by a supported mechanism can be warranted. A mere co-occurrence cannot supply that mechanism. The audit counts mistyped, unsupported and contradicted links as counterfeit and tracks unhedged conditional links separately.

The audit and the question test answer different questions. A conditional relation can contribute to an answer at the default threshold while still needing a hedge. Try varying one assumption at a time.

```bash
dens timeline cases/bp3-e05-skate --threshold supported
dens timeline cases/bp3-e05-skate --strict
```

Density is relative to an audience, evidence and questions. A profile separates surface counts, linkage, answerability and the effect of removing a relation. There is no single score or prediction of human understanding. See the [technical methodology](https://github.com/qu-reeds/dens/blob/master/docs/METHODOLOGY.md) and [limits of the pilot](research.md).
