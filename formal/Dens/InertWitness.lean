import Dens.Access
import Dens.Bound
import Dens.Effects
import Dens.Examples

/-!
# The Inert-Witness Theorem for the Existing PR #3 Kernel

In the existing PR #3 kernel (`Dens.Kernel`), a state stores `(facts, offers, used)`.
`howTrue` shows that applying an explanatory rule `r` whose conclusion is already in
`s.facts` strictly enlarges `s.used` while leaving `s.facts` unchanged.

Here we prove that in `Dens.Kernel`, `s.used` is operationally and derivationally
**inert**:
1. Erasing `s.used` commutes with `step` and `run` (`step_erase`, `run_erase`).
2. States with the same `facts` and `offers` membership (`CoreEquiv`) have identical
   success/failure and `CoreEquiv` outputs under every passage (`coreEquiv_run`).
3. After any fixed-fact use (`step u s (.use r) = some t` with `r.conclusion ∈ s.facts`),
   every continuation `xs` succeeds from `t` iff it succeeds from `s`, produces the exact
   same `facts` and `offers`, and adds no witness `w ≠ r` that was not already added
   from `s` (`inertHowTrue`).
4. In `Dens.Bound`, deleting all non-entailment rules leaves the set of height-`n`
   derivable facts completely unchanged (`inertNonEntailsBound`).

To prevent overclaiming, we also record the exact boundaries: `offers` are not inert
(`offersNotInert`), and `.entails` uses whose conclusion is fresh are not inert
(`newEntailsNotInert`).
-/

namespace Dens.InertWitness

/-- Forget all recorded witnesses while keeping accepted facts and offered rules. -/
def erase (s : State) : State := { s with used := [] }

/-- Membership equivalence on the operational core `(facts, offers)`, ignoring `used`. -/
def CoreEquiv (s₁ s₂ : State) : Prop :=
  (∀ p, p ∈ s₁.facts ↔ p ∈ s₂.facts) ∧ (∀ i, i ∈ s₁.offers ↔ i ∈ s₂.offers)

theorem coreEquiv_refl (s : State) : CoreEquiv s s :=
  ⟨fun _ => Iff.rfl, fun _ => Iff.rfl⟩

theorem coreEquiv_symm {s₁ s₂ : State} (h : CoreEquiv s₁ s₂) : CoreEquiv s₂ s₁ :=
  ⟨fun p => (h.1 p).symm, fun i => (h.2 i).symm⟩

theorem coreEquiv_trans {s₁ s₂ s₃ : State}
    (h : CoreEquiv s₁ s₂) (k : CoreEquiv s₂ s₃) : CoreEquiv s₁ s₃ :=
  ⟨fun p => (h.1 p).trans (k.1 p), fun i => (h.2 i).trans (k.2 i)⟩

theorem coreEquiv_erase (s : State) : CoreEquiv (erase s) s :=
  coreEquiv_refl s

theorem ready_erase (u : Theory) (s : State) (r : Rule) :
    ready u (erase s) r = ready u s r := rfl

theorem ready_coreEquiv {u : Theory} {s₁ s₂ : State} {r : Rule}
    (h : CoreEquiv s₁ s₂) : ready u s₁ r = ready u s₂ r := by
  apply Bool.eq_iff_iff.mpr
  simp only [ready, Bool.and_eq_true, decide_eq_true_eq, List.all_eq_true, Bool.or_eq_true]
  constructor
  · rintro ⟨⟨⟨a, b⟩, c⟩, d⟩
    exact ⟨⟨⟨a, (h.2 _).mp b⟩, fun x hx => (h.1 x).mp (c x hx)⟩, d.imp_right (h.1 _).mp⟩
  · rintro ⟨⟨⟨a, b⟩, c⟩, d⟩
    exact ⟨⟨⟨a, (h.2 _).mpr b⟩, fun x hx => (h.1 x).mpr (c x hx)⟩, d.imp_right (h.1 _).mpr⟩

theorem step_erase (u : Theory) (s : State) (a : Act) :
    (step u (erase s) a).map erase = (step u s a).map erase := by
  cases a with
  | give p =>
    simp only [step, erase]
    split <;> rfl
  | offer id =>
    simp only [step, erase]
    split <;> rfl
  | use r =>
    simp only [step, ready_erase]
    split <;> rfl

theorem run_erase (u : Theory) (s : State) (xs : List Act) :
    (run u (erase s) xs).map erase = (run u s xs).map erase := by
  induction xs generalizing s with
  | nil => rfl
  | cons a xs ih =>
    have hstep := step_erase u s a
    cases h₁ : step u (erase s) a with
    | none =>
      cases h₂ : step u s a with
      | none => simp [run, h₁, h₂]
      | some _ => simp [h₁, h₂] at hstep
    | some m₁ =>
      cases h₂ : step u s a with
      | none => simp [h₁, h₂] at hstep
      | some m₂ =>
        simp only [h₁, h₂, Option.map_some', Option.some.injEq] at hstep
        simp only [run, h₁, h₂]
        change (run u m₁ xs).map erase = (run u m₂ xs).map erase
        rw [← ih m₁, hstep, ih m₂]

theorem coreEquiv_step {u : Theory} {s₁ s₂ : State} {a : Act} (h : CoreEquiv s₁ s₂) :
    (step u s₁ a).isSome = (step u s₂ a).isSome ∧
    (∀ t₁ t₂, step u s₁ a = some t₁ → step u s₂ a = some t₂ → CoreEquiv t₁ t₂) := by
  cases a with
  | give p =>
    simp only [step]
    split
    · refine ⟨rfl, fun t₁ t₂ h₁ h₂ => ?_⟩
      cases h₁; cases h₂
      exact ⟨fun x => by simp [mem_add, h.1 x], h.2⟩
    · exact ⟨rfl, fun _ _ h₁ => by cases h₁⟩
  | offer id =>
    simp only [step]
    split
    · refine ⟨rfl, fun t₁ t₂ h₁ h₂ => ?_⟩
      cases h₁; cases h₂
      exact ⟨h.1, fun i => by simp [mem_add, h.2 i]⟩
    · exact ⟨rfl, fun _ _ h₁ => by cases h₁⟩
  | use r =>
    simp only [step, ready_coreEquiv h]
    split
    · refine ⟨rfl, fun t₁ t₂ h₁ h₂ => ?_⟩
      cases h₁; cases h₂
      exact ⟨fun x => by simp [mem_add, h.1 x], h.2⟩
    · exact ⟨rfl, fun _ _ h₁ => by cases h₁⟩

theorem coreEquiv_run {u : Theory} {s₁ s₂ : State} {xs : List Act} (h : CoreEquiv s₁ s₂) :
    (run u s₁ xs).isSome = (run u s₂ xs).isSome ∧
    (∀ t₁ t₂, run u s₁ xs = some t₁ → run u s₂ xs = some t₂ → CoreEquiv t₁ t₂) := by
  induction xs generalizing s₁ s₂ with
  | nil =>
    exact ⟨rfl, fun t₁ t₂ h₁ h₂ => by
      simp [run] at h₁ h₂
      subst h₁; subst h₂
      exact h⟩
  | cons a xs ih =>
    have hs := coreEquiv_step (u := u) (a := a) h
    cases h₁ : step u s₁ a with
    | none =>
      have h₂ : step u s₂ a = none := by
        cases h₂ : step u s₂ a with
        | none => rfl
        | some _ => simp [h₁, h₂] at hs
      simp [run, h₁, h₂]
    | some m₁ =>
      cases h₂ : step u s₂ a with
      | none => simp [h₁, h₂] at hs
      | some m₂ =>
        have hm : CoreEquiv m₁ m₂ := hs.2 m₁ m₂ h₁ h₂
        simpa [run, h₁, h₂] using ih hm

/-- Helper invariant: adding one extra witness `r` to `s.used` while keeping `facts` and
    `offers` identical is preserved identically along every continuation `xs`. -/
private theorem run_withExtraWitness {u : Theory} {s t : State} {r : Rule} {xs : List Act}
    (hf : t.facts = s.facts) (ho : t.offers = s.offers)
    (hw : ∀ w, w ∈ t.used ↔ w = r ∨ w ∈ s.used) :
    (run u t xs).isSome = (run u s xs).isSome ∧
    ∀ s' t', run u s xs = some s' → run u t xs = some t' →
      t'.facts = s'.facts ∧ t'.offers = s'.offers ∧
      (∀ w, w ∈ t'.used ↔ w = r ∨ w ∈ s'.used) := by
  induction xs generalizing s t with
  | nil =>
    refine ⟨rfl, fun s' t' hs ht => ?_⟩
    simp [run] at hs ht
    subst hs; subst ht
    exact ⟨hf, ho, hw⟩
  | cons a xs ih =>
    have hcore : CoreEquiv t s := ⟨fun p => by rw [hf], fun i => by rw [ho]⟩
    have hready : ∀ r', ready u t r' = ready u s r' := fun r' => ready_coreEquiv hcore
    cases a with
    | give p =>
      simp only [run, step]
      split
      · exact ih (by simp [hf]) ho hw
      · exact ⟨rfl, fun _ _ hs => by simp at hs⟩
    | offer id =>
      simp only [run, step]
      split
      · exact ih hf (by simp [ho]) hw
      · exact ⟨rfl, fun _ _ hs => by simp at hs⟩
    | use r' =>
      simp only [run, step, hready]
      split
      · refine ih (by simp [hf]) ho (fun w => ?_)
        simp only [mem_add, hw]
        exact or_left_comm
      · exact ⟨rfl, fun _ _ hs => by simp at hs⟩

/-- **Inert-Witness Theorem (fixed-fact use form).**
    Under the exact hypotheses of PR #3's `howTrue` (`step u s (.use r) = some t` with
    `r.conclusion ∈ s.facts`), recording `r` in `t.used` has zero operational effect on
    any future passage `xs`:
    - `xs` succeeds from `t` iff it succeeds from `s`;
    - final `facts` and `offers` are identical;
    - no other witness `w ≠ r` becomes usable in `t'` unless it is already usable in `s'`. -/
theorem inertHowTrue {u : Theory} {s t : State} {r : Rule}
    (ok : step u s (.use r) = some t) (known : r.conclusion ∈ s.facts) (xs : List Act) :
    erase t = erase s ∧
    (run u t xs).isSome = (run u s xs).isSome ∧
    ∀ s' t', run u s xs = some s' → run u t xs = some t' →
      t'.facts = s'.facts ∧ t'.offers = s'.offers ∧
      (∀ w, w ∈ t'.used ↔ w = r ∨ w ∈ s'.used) := by
  have ht : t = { s with used := add r s.used } := by
    cases checked.mp ok
    simp [add, known]
  subst ht
  refine ⟨rfl, run_withExtraWitness rfl rfl (fun w => mem_add)⟩

/-- Restrict a theory to its `.entails` rules only. -/
def entailsOnly (u : Theory) : Theory :=
  { u with rules := u.rules.filter (·.kind == .entails) }

private theorem admitFact_entailsOnly (u : Theory) (p : String) :
    (entailsOnly u).admitFact p = u.admitFact p := rfl

private theorem permits_entailsOnly (u : Theory) (c : Cert) :
    (entailsOnly u).permits c = u.permits c := rfl

private theorem admitRule_entailsOnly (u : Theory) (r : Rule) :
    (entailsOnly u).admitRule r = (u.admitRule r && (r.kind == .entails)) := by
  unfold Theory.admitRule
  rw [permits_entailsOnly]
  have hf : (entailsOnly u).admitFact = u.admitFact := rfl
  rw [hf]
  have hmem : decide (r ∈ (entailsOnly u).rules) = (decide (r ∈ u.rules) && (r.kind == .entails)) := by
    apply Bool.eq_iff_iff.mpr
    simp [entailsOnly, List.mem_filter]
  rw [hmem]
  cases (r.kind == .entails) <;> simp

/-- **Inert-Witness Theorem (bounded-layer form).**
    In `Dens.Bound`, removing every non-entailment rule from `u` leaves `Within` and
    the set of height-`n` derivable facts completely unchanged. -/
theorem within_entailsOnly {u : Theory} {g o : List String} {n : Nat} {p : String} :
    Within u g o n p ↔ Within (entailsOnly u) g o n p := by
  constructor
  · intro h
    induction h with
    | base hg => exact .base hg
    | @derive n r ok ho hk _ ih =>
      have ok' : (entailsOnly u).admitRule r = true := by
        rw [admitRule_entailsOnly, ok, hk]; rfl
      exact .derive ok' ho hk ih
  · intro h
    induction h with
    | base hg => exact .base hg
    | @derive n r ok ho hk _ ih =>
      rw [admitRule_entailsOnly, Bool.and_eq_true] at ok
      exact .derive ok.1 ho hk ih

theorem inertNonEntailsBound (u : Theory) (g o : List String) (n : Nat) (p : String) :
    p ∈ (layer u g o n).facts ↔ p ∈ (layer (entailsOnly u) g o n).facts := by
  rw [bounded, bounded]
  exact within_entailsOnly

/-! ### Exact Boundaries (Non-Overclaim Controls) -/

/-- Boundary 1: `offers` are NOT inert. Equal `facts` alone do not determine typing. -/
theorem offersNotInert :
    ∃ s t : State, s.facts = t.facts ∧
      step Film.u s (.use Film.R_hop) = none ∧
      (step Film.u t (.use Film.R_hop)).isSome = true := by
  refine ⟨{ facts := ["c_word", "c_entry"] },
          { facts := ["c_word", "c_entry"], offers := ["R_hop"] },
          rfl, by decide, by decide⟩

/-- Boundary 2: An `.entails` use that introduces a *fresh* conclusion is NOT inert,
    because its new fact can feed a subsequent rule. -/
theorem newEntailsNotInert :
    let cA : Cert := ⟨"a", .verified, ["ev"], []⟩
    let cB : Cert := ⟨"b", .verified, ["ev"], []⟩
    let cC : Cert := ⟨"c", .verified, ["ev"], []⟩
    let r1 : Rule := ⟨⟨"R1", .verified, ["ev"], []⟩, .entails, ["a"], "b"⟩
    let r2 : Rule := ⟨⟨"R2", .verified, ["ev"], []⟩, .entails, ["b"], "c"⟩
    let u : Theory := ⟨[cA, cB, cC], [r1, r2], ["ev"], []⟩
    let s : State := ⟨["a"], ["R1", "R2"], []⟩
    ∃ t, step u s (.use r1) = some t ∧
      step u s (.use r2) = none ∧
      (step u t (.use r2)).isSome = true := by
  refine ⟨⟨["b", "a"], ["R1", "R2"], [⟨⟨"R1", .verified, ["ev"], []⟩, .entails, ["a"], "b"⟩]⟩,
    by decide, by decide, by decide⟩

end Dens.InertWitness
