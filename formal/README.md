# Checking what a passage makes accessible

Try the collision in the taxi tutorial. The program reports a possible shared
path at `x1`. At that point a reader can repeat the answer. Can they exhibit the
dependency? Ask for the **same claim** again at `e12`.

## Run from the repository root

Python 3.11+ and the Lean 4.19.0 toolchain with Lake are required for the
combined check. There are no Mathlib or private corpus dependencies. With
elan installed the [pin](lean-toolchain) selects the toolchain inside `formal/`.

```sh
python -m pip install -e '.[test]'
(cd formal && lake build && lake env lean Audit.lean)
dens effects cases/wend-catch --focus c_same --at x1
dens effects cases/wend-catch --focus c_same --at e12
dens effects cases/wend-catch --focus c_same --at e12 --strict
python -m pytest -q tests/test_effects.py tests/test_graphs.py
```

The first reply has an accepted claim and no reasons. The second still has
the same accepted claim. Its `reasons` include `R_same` with three premises.
The last drops it because the adjudicated map calls the link implicit.
The checker does not decide which reading a person takes.

If running without installing the Python package, set `PYTHONPATH=src` and
use `python -m dens.effects` in place of `dens effects`. From another directory
set `DENS_REPLAY` to the absolute path to `formal/.lake/build/bin/replay`.
After changing Lean sources, rebuild before using the CLI. The integration
tests build automatically unless that variable is set. They skip when neither
Lake nor a checker is available. The separate audit examines transitive
axiom dependencies of theorems in Dens, allowing only the standard
`propext`, `Quot.sound` and `Classical.choice`.

## Examine and change an interpretation

```sh
dens effects cases/mibz2-post9/v053 --focus c_hop
dens effects cases/mibz2-post9/v062 --focus c_pack --assume R_why
dens effects cases/bp3-e05-skate --focus s_used --at e29 --assume all
dens effects cases/bp3-e05-skate --focus s_used --at e36 --assume all
dens effects cases/bp3-e05-skate --focus s_used --at e36 --assume all --withhold ev_gal
dens effects cases/wend-catch --budget 0 --focus c_same
```

- Without `--focus`, JSON includes U certificates and a trace from `prior`.
  `ids` come from M or the audience. `mapping` retains span or edge references.
  `audit` and `pilot` are the original method's diagnostics. The audit covers
  the full map even under strict filtering. `state.ok` records the result
  of each corresponding action. A rejected probe has no effect on subsequent
  actions. CLI success means the Python projection and Lean checks agree.
  **Inspect rejected probes** before calling a passage admissible.
- `--focus` selects one claim. `accepted` gives a shortest derivation view,
  `reasons` the incoming explanatory witnesses, `consequences` the outgoing
  ones, `other` the remaining kinds. Every use needs the whole premise list.
  A consequence can be a qualified historical or causal dependence.
  Only an entailment can establish a previously unavailable claim here.
- `--assume ID` enables one modelled or conditional U record or one with an
  explicit condition. Repeat for all necessary endpoints and rules. No keys
  are on by default. `all` is an exploratory sensitivity run. Review `scope`
  and the evidence limits in U. The supplied gloss may only name a model.
  Scope is fixed per run. `--withhold ID` removes an evidence source.
- `--budget N` bounds proof height from the givens at each prefix. Givens
  cost zero. Three is the default. Budget exhaustion leaves a question open.
  The operational checker sees explicit commands. Search in the bridge tries
  offered rules again as new premises arrive. Thus reversing *uses* can fail
  even when permuting *offers* preserves the final answers.

## Reproduce the small experiment

```sh
python experiments/effects/receipt.py
python experiments/effects/slices.py | diff -u formal/Dens/Slices.lean -
dens plain experiments/effects/wend.dens.md
```

[Results](../experiments/effects/RESULTS.md) include both readings and
the direct and reveal schedules for the [ordered account](../experiments/effects/wend.dens.md).
[The generator](../experiments/effects/receipt.py) shows the Python API for
choosing questions, scheduling and verifying a draft. Tests compare both
generated files verbatim. The small Lean examples use slices of U, including
counterfactual disclosures. Full map replay checks the observed prefixes.
Only structural data is needed for the documentary.

## Where the arguments live

| Question | Checked definitions and results |
|---|---|
| Which steps are well typed? | [Kernel](Dens/Kernel.lean) · `checked`, `preserves`, `soundStep` |
| What changes when all accepted facts stay fixed? | [Access](Dens/Access.lean) · `howTrue`, `noGain`, `sound`, `invariant` |
| Which distinctions matter to a question? | [Questions](Dens/Questions.lean) · `visibleUse`, `redundant`, `sameAnsweredWhy` |
| Which records are available at finite height? | [Bound](Dens/Bound.lean) · `bounded`, `boundedWitness`, `moreBudget` |
| Does the denotation describe execution? | [Effects](Dens/Effects.lean) · `adequacy`, `compose`, quantale laws and failed joins |
| Which stronger laws hold for deterministic passages? | [Replay](Dens/Replay.lean) · `leftRegular`, `idempotent` |
| What do these proofs say about the examples? | [Domain](Dens/Domain.lean), [Examples](Dens/Examples.lean), [TaxiModel](Dens/TaxiModel.lean) |
| Are witnesses inert in the PR #3 kernel? | [InertWitness](Dens/InertWitness.lean) · `run_erase`, `coreEquiv_run`, `inertHowTrue`, `inertNonEntailsBound` |
| How can witnesses serve as typed premises? | [WitnessKernel](Dens/WitnessKernel.lean), [WitnessBound](Dens/WitnessBound.lean) · `wChecked`, `wSound`, `wLeftRegular`, `wBounded`, `embed_run` |
| When does fixed-fact witness gain enrich capability? | [ObsEquiv](Dens/ObsEquiv.lean) · `factoring_behavEq`, `coarse_behavEq`, `capEnrichedAtFixedFacts`, `coarseObserverSeparation`, `nonMonotoneBreaksLeftRegular` |
| What do the banana FD and Wend pub-year probes prove? | [ProbeModels](Dens/ProbeModels.lean) · `wordDoesNotDetermineNext`, `separates_iff_injective`, `pubYearCollides`, `bananaCapEnriched`, `wendPubYearCapEnriched` |
| How do persistent knowledge, focus, and retrieval separate? | [Focus](Dens/Focus.lean) · `focusChecked`, `sound_kernel_run`, `focus_truth_sound`, `zeroCost_run_iff`, `withinFocus_sound` |
| When do callbacks and soft eRST costs change derivations? | [FocusLaws](Dens/FocusLaws.lean) · `runFocus_monotone`, `fifo_not_monotone`, `leftRegular_fails`, `idempotent_passage_fails`, `recall_necessary_for_gain`, `soft_cost_never_hard_gate` |

## Two extensions that don't share an algebra

Each extends the first engine in its own direction, and neither imports the other. A law proved for one is not a law of the other.

| | [Witness premises](Dens/WitnessKernel.lean) · `wreplay` | [Bounded focus](Dens/Focus.lean) · `focus-replay` |
|---|---|---|
| What it adds | a rule can require an earlier *explanation* | recalling a claim costs something once it leaves a small working set |
| Is anything lost over time? | no: a usable step stays usable | yes: a step can become unavailable as focus moves on |
| Does repeating a passage change anything? | no: `wLeftRegular`, `wIdempotent` | yes: `Toy.leftRegular_fails`, `Toy.idempotent_passage_fails` |
| When is it the first engine again? | no rule has a witness premise: `embed_run` | every retrieval is free: `zeroCost_run_iff` |

Nothing here defines or claims a combined engine. A witness that can be forgotten would need new definitions and new proofs.

Research records: [the first engine](../journal/2026-12-30-checked-effects.md),
[witness premises](../journal/2026-12-30-witness-premises.md) and [its review](../journal/2026-12-30-witness-premises-review.md),
[bounded focus](../journal/2026-12-30-focus-retrieval.md) and [its review](../journal/2026-12-30-focus-retrieval-review.md).
They hold the source readings, counterexamples, rejected designs, scope and trust boundary.
