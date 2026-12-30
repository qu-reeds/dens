# What changed when the answer stayed the same?

30 December 2026 · laboratory record · [previous proposal](2026-12-30-inferential-effects.md)

## 1. Start from what the pilot already does

Local integration a5a7cc7 joins f8e08d2 and [PR 1](https://github.com/qu-reeds/dens/pull/1)
at 0713abe. Only the README needed reconciliation. No site branch or corpus run.
Read the [brief](2026-12-29-manifest-density.md), [method](../docs/METHODOLOGY.md),
[results](../docs/FINDINGS.md) and [corrections](../docs/JOURNAL.md) alongside the code.

In [disclose.py](../src/dens/disclose.py), a why-goal already requires a relation and
its premises. The timeline keeps disclosures, alternatives still live, apparent versus
warranted claims, and the last required unit of each map entry. But
`ground.closure` selects one best route, often just “given”, and
`explained.setdefault` retains one incoming relation. Neither can report a second
reason for a previously explained fact. Preserve the interpretations, the priors,
question alternatives and the strict/charitable distinction. Add a proof-relevant
record and check explicit uses in sequence. Keep the pilot intact as a comparator.

A substantive departure to test is to allow only `entails` to introduce a conclusion
by inference. For every other type require the conclusion too before recording the
link. This sacrifices some pilot predictions. It avoids treating evidence, a design
motive or a qualified historical account as a truth-preserving rule. In particular
the timeline can *mention* an unusable relation. A proof cannot *use* it yet.
A rule's scope belongs to a fixed run. Change assumptions by replaying.

## Reading notes and reuse boundary

- [Groenendijk & Stokhof, Changing the Context](https://stokhof.org/wp-content/uploads/2017/06/groenendijk-stokhof_cc.pdf),
  opening discussion and Figs 1–2. Reuse context change potential and successive
  application. Eliminating worlds inconsistent with an already accepted sentence
  does nothing. Their own move beyond elimination retains discourse items, including
  co-valued items. Here the extra objects are accessible arguments. No variable
  binding, quantification, reference resolution or claim of implementing their system.
- [Lascarides & Asher, SDRT](https://homepages.inf.ed.ac.uk/alex/papers/iwcs4.pdf),
  §§4.1, 5.2, example (8). For a veridical relation compose two segment updates
  and a relation-specific constraint. Explanation(α,β) entails cause(eβ,eα)
  in the interpreted logical form. The glue logic distinguishes discourse evidence
  cause_D(β,α) from this cause and defaults to an attachment defeasibly. This already
  handles a crucial distinction. Borrow the update/test structure and the separation
  of interpretation from content. Our M supplies an interpretation, and U adds a
  separate evidence check. No glue logic, right frontier, maximisation of coherence,
  correction or inference of attachment. Later reasons can point to earlier outcomes.
- [Zeldes et al., eRST](https://aclanthology.org/2025.cl-1.3.pdf), SDRT comparison
  and §3, especially Fig. 7 and pp. 34–36. Keep the primary nuclearity structure
  and restricted secondary edges (orphan markers or licensed morphosyntax) in D.
  Neither a U hyperedge nor the availability of an argument licenses a secondary
  edge. An eRST causal-result label does not assert an SDRT logical form in Lean.
  Pilot secondary annotations had no matches. The near-zero length-controlled
  connective correlation and the inconclusive Wend reader comparison are reasons
  to avoid treating signals or machine answers as understanding.
- [Gordon, Polymorphic Iterable Sequential Effect Systems](https://csgordon.github.io/publications/toplas21/toplas21.pdf),
  Def. 3.1. Partial binary join and partial monoid, distribution on both sides
  **including definedness**. The unit need not be bottom. Distinguish this from
  the stronger ordinary complete unital quantale of all relations. Test the image of
  the actual checker separately. No polymorphism, iteration operator or inference
  of human choices follows from these laws.
