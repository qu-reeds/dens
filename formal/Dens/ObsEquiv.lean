import Dens.WitnessBound

/-!
# Observation-Relative Equivalence, Capability Enrichment, and Counterexamples

In `Dens.InertWitness`, we proved that in PR #3's kernel, `CoreEquiv s₁ s₂` (equal facts
and offers) implies full contextual equivalence on future derivations.

Here we develop the observer-relative semantics for `Dens.Witness`:
1. **Observation-relative behavioral equivalence (`ObsBehavEq u obs`)** and
   **passage equivalence (`PassObsEq u obs`)**, with equivalence and congruence laws.
2. **Factoring Congruence Theorem (`factoring_behavEq`, `coarse_behavEq`)**:
   static equivalence under `obsCore` plus agreement on all `WReq`s used by `u`
   (in particular, agreement on `obsWhy` in theories using only `.explains`) IS a
   congruence for `obsFacts`.
3. **Capability Enrichment at Fixed Accepted Facts (`capEnrichedAtFixedFacts`)**:
   constructs a single fixed-fact witness step `wStep u s₁ (.use w₁) = some s₂` with
   `s₂.facts = s₁.facts` and `s₂.offers = s₁.offers`, yet `FactCapEnriched u s₁ s₂`
   (a typed continuation derives a brand-new fact from `s₂` that fails from `s₁`) and
   `¬ ObsBehavEq u obsFacts s₁ s₂`. This constructively refutes the inert-witness
   property for `Dens.Witness`.
4. **Coarse-Observer Separation (`coarseObserverSeparation`)**:
   two states that agree on `facts`, `offers`, and `obsWhy` (same explained conclusions,
   e.g. `R_why` vs `R_why2` for `c_pack`) are separated by a typed continuation using
   `WReq.explainsFrom`.
5. **Non-Monotone Limitation Counterexample (`nonMonotoneBreaksLeftRegular`)**:
   proves that allowing a negative witness requirement ("no witness for `p` in `s.used`")
   breaks both monotonicity and left-regularity (`xyx = xy`).
-/

namespace Dens.Witness

/-! ### Observers and Equivalence Relations -/

/-- Membership predicate on accepted facts (static truth-conditional view). -/
def obsFacts (s : WState) : String → Prop := fun p => p ∈ s.facts

/-- Membership predicates on the operational core `(facts, offers)`. -/
def obsCore (s : WState) : (String → Prop) × (String → Prop) :=
  (fun p => p ∈ s.facts, fun i => i ∈ s.offers)

/-- Coarse witness observer: only which claims have *some* explanatory witness. -/
def obsWhy (s : WState) : String → Prop :=
  fun p => ∃ w ∈ s.used, w.kind.explains = true ∧ w.conclusion = p

/-- Generic key-projection observer over used witnesses (generalizing `Questions.visible`). -/
def obsKey {α : Type} (key : WRule → α) (s : WState) : α → Prop :=
  fun k => ∃ w ∈ s.used, key w = k

def StaticEq {Ω : Type} (obs : WState → Ω) (s₁ s₂ : WState) : Prop :=
  obs s₁ = obs s₂

/-- Two states are observation-equivalent under `u` and `obs` when every continuation
    `xs` succeeds identically and yields the same observation. -/
def ObsBehavEq {Ω : Type} (u : WTheory) (obs : WState → Ω) (s₁ s₂ : WState) : Prop :=
  ∀ xs : List WAct, (wRun u s₁ xs).map obs = (wRun u s₂ xs).map obs

theorem obsBehavEq_refl {Ω : Type} (u : WTheory) (obs : WState → Ω) (s : WState) :
    ObsBehavEq u obs s s := fun _ => rfl

theorem obsBehavEq_symm {Ω : Type} {u : WTheory} {obs : WState → Ω} {s₁ s₂ : WState}
    (h : ObsBehavEq u obs s₁ s₂) : ObsBehavEq u obs s₂ s₁ :=
  fun xs => (h xs).symm

theorem obsBehavEq_trans {Ω : Type} {u : WTheory} {obs : WState → Ω} {s₁ s₂ s₃ : WState}
    (h : ObsBehavEq u obs s₁ s₂) (k : ObsBehavEq u obs s₂ s₃) : ObsBehavEq u obs s₁ s₃ :=
  fun xs => (h xs).trans (k xs)

theorem obsBehavEq_static {Ω : Type} {u : WTheory} {obs : WState → Ω} {s₁ s₂ : WState}
    (h : ObsBehavEq u obs s₁ s₂) : StaticEq obs s₁ s₂ := by
  have h0 := h []
  simp [wRun] at h0
  exact h0

theorem obsBehavEq_congr_run {Ω : Type} {u : WTheory} {obs : WState → Ω}
    {s₁ s₂ t₁ t₂ : WState} {ys : List WAct}
    (h : ObsBehavEq u obs s₁ s₂)
    (h₁ : wRun u s₁ ys = some t₁) (h₂ : wRun u s₂ ys = some t₂) :
    ObsBehavEq u obs t₁ t₂ := by
  intro xs
  have hcat := h (ys ++ xs)
  rw [wRun_append, wRun_append, h₁, h₂] at hcat
  exact hcat

/-- Passage-level observation-relative equivalence under arbitrary starting states and suffixes. -/
def PassObsEq {Ω : Type} (u : WTheory) (obs : WState → Ω) (xs ys : List WAct) : Prop :=
  ∀ s zs, (wRun u s (xs ++ zs)).map obs = (wRun u s (ys ++ zs)).map obs

theorem passObsEq_refl {Ω : Type} (u : WTheory) (obs : WState → Ω) (xs : List WAct) :
    PassObsEq u obs xs xs := fun _ _ => rfl

theorem passObsEq_symm {Ω : Type} {u : WTheory} {obs : WState → Ω} {xs ys : List WAct}
    (h : PassObsEq u obs xs ys) : PassObsEq u obs ys xs :=
  fun s zs => (h s zs).symm

theorem passObsEq_trans {Ω : Type} {u : WTheory} {obs : WState → Ω} {xs ys ws : List WAct}
    (h : PassObsEq u obs xs ys) (k : PassObsEq u obs ys ws) : PassObsEq u obs xs ws :=
  fun s zs => (h s zs).trans (k s zs)

theorem passObsEq_congr_right {Ω : Type} {u : WTheory} {obs : WState → Ω}
    {xs ys suffix : List WAct} (h : PassObsEq u obs xs ys) :
    PassObsEq u obs (xs ++ suffix) (ys ++ suffix) := by
  intro s zs
  simpa [List.append_assoc] using h s (suffix ++ zs)

theorem passObsEq_congr_left {Ω : Type} {u : WTheory} {obs : WState → Ω}
    {prefix_ xs ys : List WAct} (h : PassObsEq u obs xs ys) :
    PassObsEq u obs (prefix_ ++ xs) (prefix_ ++ ys) := by
  intro s zs
  rw [List.append_assoc, List.append_assoc, wRun_append, wRun_append]
  cases wRun u s prefix_ with
  | none => rfl
  | some mid => exact h mid zs

/-! ### Factoring Congruence: When Static Equivalence Implies Behavioral Equivalence -/

/-- Two states agree on the operational core AND on every witness requirement appearing
    in `u.rules`. -/
def TheoryAgree (u : WTheory) (s₁ s₂ : WState) : Prop :=
  obsCore s₁ = obsCore s₂ ∧
  ∀ r ∈ u.rules, ∀ req ∈ r.witnessPremises, req.sat s₁.used = req.sat s₂.used

private theorem obsCore_iff {s₁ s₂ : WState} (h : obsCore s₁ = obsCore s₂) :
    (∀ p, p ∈ s₁.facts ↔ p ∈ s₂.facts) ∧ (∀ i, i ∈ s₁.offers ↔ i ∈ s₂.offers) := by
  have hf : (obsCore s₁).1 = (obsCore s₂).1 := congrArg Prod.fst h
  have ho : (obsCore s₁).2 = (obsCore s₂).2 := congrArg Prod.snd h
  constructor
  · intro p; exact Eq.to_iff (congrFun hf p)
  · intro i; exact Eq.to_iff (congrFun ho i)

private theorem obsCore_mk {s₁ s₂ : WState}
    (hf : ∀ p, p ∈ s₁.facts ↔ p ∈ s₂.facts)
    (ho : ∀ i, i ∈ s₁.offers ↔ i ∈ s₂.offers) : obsCore s₁ = obsCore s₂ := by
  apply Prod.ext
  · funext p; exact propext (hf p)
  · funext i; exact propext (ho i)

theorem wReady_theoryAgree {u : WTheory} {s₁ s₂ : WState} {r : WRule}
    (h : TheoryAgree u s₁ s₂) : wReady u s₁ r = wReady u s₂ r := by
  have ⟨hf, ho⟩ := obsCore_iff h.1
  by_cases hmem : r ∈ u.rules
  · apply Bool.eq_iff_iff.mpr
    simp only [wReady, Bool.and_eq_true, decide_eq_true_eq, List.all_eq_true, Bool.or_eq_true]
    constructor
    · rintro ⟨⟨⟨⟨a, b⟩, c⟩, ws⟩, d⟩
      exact ⟨⟨⟨⟨a, (ho _).mp b⟩, fun x hx => (hf x).mp (c x hx)⟩,
        fun req hreq => (h.2 r hmem req hreq) ▸ ws req hreq⟩,
        d.imp_right (hf _).mp⟩
    · rintro ⟨⟨⟨⟨a, b⟩, c⟩, ws⟩, d⟩
      exact ⟨⟨⟨⟨a, (ho _).mpr b⟩, fun x hx => (hf x).mpr (c x hx)⟩,
        fun req hreq => (h.2 r hmem req hreq).symm ▸ ws req hreq⟩,
        d.imp_right (hf _).mpr⟩
  · have ha : u.admitRule r = false := by
      simp [WTheory.admitRule, hmem]
    simp [wReady, ha]

theorem theoryAgree_step {u : WTheory} {s₁ s₂ : WState} {a : WAct}
    (h : TheoryAgree u s₁ s₂) :
    (wStep u s₁ a).isSome = (wStep u s₂ a).isSome ∧
    (∀ t₁ t₂, wStep u s₁ a = some t₁ → wStep u s₂ a = some t₂ → TheoryAgree u t₁ t₂) := by
  have ⟨hf, ho⟩ := obsCore_iff h.1
  cases a with
  | give p =>
    simp only [wStep]
    split
    · refine ⟨rfl, fun t₁ t₂ h₁ h₂ => ?_⟩
      cases h₁; cases h₂
      exact ⟨obsCore_mk (fun x => by simp [mem_add, hf x]) ho, h.2⟩
    · exact ⟨rfl, fun _ _ h₁ => by cases h₁⟩
  | offer id =>
    simp only [wStep]
    split
    · refine ⟨rfl, fun t₁ t₂ h₁ h₂ => ?_⟩
      cases h₁; cases h₂
      exact ⟨obsCore_mk hf (fun i => by simp [mem_add, ho i]), h.2⟩
    · exact ⟨rfl, fun _ _ h₁ => by cases h₁⟩
  | use r =>
    simp only [wStep, wReady_theoryAgree h]
    split
    · refine ⟨rfl, fun t₁ t₂ h₁ h₂ => ?_⟩
      cases h₁; cases h₂
      refine ⟨obsCore_mk (fun x => by simp [mem_add, hf x]) ho, fun r' hr' req hreq => ?_⟩
      apply Bool.eq_iff_iff.mpr
      simp only [WReq.sat_iff, mem_add]
      have hsat : req.sat s₁.used = true ↔ req.sat s₂.used = true := by
        rw [h.2 r' hr' req hreq]
      simp only [WReq.sat_iff] at hsat
      constructor
      · rintro ⟨w, rfl | hw, hm⟩
        · exact ⟨w, .inl rfl, hm⟩
        · obtain ⟨w', hw', hm'⟩ := hsat.mp ⟨w, hw, hm⟩
          exact ⟨w', .inr hw', hm'⟩
      · rintro ⟨w, rfl | hw, hm⟩
        · exact ⟨w, .inl rfl, hm⟩
        · obtain ⟨w', hw', hm'⟩ := hsat.mpr ⟨w, hw, hm⟩
          exact ⟨w', .inr hw', hm'⟩
    · exact ⟨rfl, fun _ _ h₁ => by cases h₁⟩

/-- **Factoring Congruence Theorem.**
    Agreement on `obsCore` and on every witness requirement in `u.rules` implies full
    behavioral equivalence on `obsCore` (and therefore on `obsFacts`). -/
theorem factoring_behavEq {u : WTheory} {s₁ s₂ : WState} (h : TheoryAgree u s₁ s₂) :
    ObsBehavEq u obsCore s₁ s₂ := by
  intro xs
  induction xs generalizing s₁ s₂ with
  | nil => simp [wRun, h.1]
  | cons a xs ih =>
    have hs := theoryAgree_step (u := u) (a := a) h
    cases h₁ : wStep u s₁ a with
    | none =>
      have h₂ : wStep u s₂ a = none := by
        cases h₂ : wStep u s₂ a with
        | none => rfl
        | some _ => simp [h₁, h₂] at hs
      simp [wRun, h₁, h₂]
    | some m₁ =>
      cases h₂ : wStep u s₂ a with
      | none => simp [h₁, h₂] at hs
      | some m₂ =>
        simpa [wRun, h₁, h₂] using ih (hs.2 m₁ m₂ h₁ h₂)

theorem factoring_behavEq_facts {u : WTheory} {s₁ s₂ : WState} (h : TheoryAgree u s₁ s₂) :
    ObsBehavEq u obsFacts s₁ s₂ := by
  intro xs
  have hc := factoring_behavEq h xs
  cases h₁ : wRun u s₁ xs with
  | none =>
    cases h₂ : wRun u s₂ xs with
    | none => rfl
    | some _ => simp [h₁, h₂] at hc
  | some t₁ =>
    cases h₂ : wRun u s₂ xs with
    | none => simp [h₁, h₂] at hc
    | some t₂ =>
      simp only [h₁, h₂, Option.map_some', Option.some.injEq] at hc ⊢
      exact congrArg Prod.fst hc

/-- A theory whose witness premises only ask whether a claim has *some* explanation. -/
def UsesOnlyExplains (u : WTheory) : Prop :=
  ∀ r ∈ u.rules, ∀ req ∈ r.witnessPremises, ∃ p, req = .explains p

/-- In any theory using only `.explains`, two states agreeing on `(facts, offers)` and
    on `obsWhy` (the coarse set of explained claims) are behaviorally `obsFacts`-equivalent,
    even if their underlying witness records differ completely. -/
theorem coarse_behavEq {u : WTheory} (hc : UsesOnlyExplains u) {s₁ s₂ : WState}
    (hcore : obsCore s₁ = obsCore s₂) (hwhy : obsWhy s₁ = obsWhy s₂) :
    ObsBehavEq u obsFacts s₁ s₂ := by
  apply factoring_behavEq_facts
  refine ⟨hcore, fun r hr req hreq => ?_⟩
  obtain ⟨p, rfl⟩ := hc r hr req hreq
  apply Bool.eq_iff_iff.mpr
  have hp : obsWhy s₁ p ↔ obsWhy s₂ p := Eq.to_iff (congrFun hwhy p)
  simpa [WReq.sat_iff, WReq.matchesRule, obsWhy] using hp

/-! ### Capability Preorder and Capability Enrichment at Fixed Accepted Facts -/

/-- State `s₂` has at least the fact-derivation capability of `s₁` under `u`. -/
def FactCapLe (u : WTheory) (s₁ s₂ : WState) : Prop :=
  ∀ xs t₁, wRun u s₁ xs = some t₁ →
    ∃ t₂, wRun u s₂ xs = some t₂ ∧ (∀ p, p ∈ t₁.facts → p ∈ t₂.facts)

theorem wExtends_factCapLe {u : WTheory} {s₁ s₂ : WState} (e : WExtends s₁ s₂) :
    FactCapLe u s₁ s₂ := by
  intro xs t₁ h₁
  obtain ⟨t₂, h₂, ext⟩ := wRun_mono h₁ e
  exact ⟨t₂, h₂, fun p hp => ext.1 hp⟩

/-- Strict capability enrichment: `s₂` preserves all derivations of `s₁` AND enables
    a continuation that derives a brand-new accepted fact `p ∉ s₁.facts` where `s₁` fails. -/
def FactCapEnriched (u : WTheory) (s₁ s₂ : WState) : Prop :=
  FactCapLe u s₁ s₂ ∧
  ∃ xs t₂ p, wRun u s₁ xs = none ∧ wRun u s₂ xs = some t₂ ∧ p ∈ t₂.facts ∧ p ∉ s₁.facts

/-! ### Refutation of Inert-Witness Property & Capability Enrichment at Fixed Facts -/

namespace CapExample
def ev : List String := ["ev"]
def cPrem : Cert := ⟨"p_basis", .verified, ev, []⟩
def cKnown : Cert := ⟨"p_known", .verified, ev, []⟩
def cTransfer : Cert := ⟨"p_transfer", .verified, ev, []⟩

/-- An explanatory witness whose conclusion `p_known` is already accepted. -/
def rWhy : WRule := ⟨⟨"R_why", .verified, ev, []⟩, .mechanism, ["p_basis"], [], "p_known"⟩

/-- A witness-dependent entailment: requires an explanation of `p_known` avoiding `"p_pack"`. -/
def rTransfer : WRule :=
  ⟨⟨"R_transfer", .verified, ev, []⟩, .entails, [], [.explainsAvoid "p_known" "p_pack"], "p_transfer"⟩

def u : WTheory := ⟨[cPrem, cKnown, cTransfer], [rWhy, rTransfer], ev, []⟩

def s₁ : WState := ⟨["p_known", "p_basis"], ["R_why"], []⟩
def s₂ : WState := ⟨["p_known", "p_basis"], ["R_why"], [rWhy]⟩

/-- **Capability Enrichment at Fixed Accepted Facts (and Refutation of Inert Witnesses).**
    A single non-entailment explanatory step `.use rWhy` keeps BOTH `facts` and `offers`
    strictly identical, yet strictly enriches fact-derivation capability: a typed
    continuation derives `p_transfer ∉ s₁.facts` from `s₂` while failing from `s₁`.
    Consequently, `StaticEq obsCore s₁ s₂` holds while `ObsBehavEq u obsFacts s₁ s₂` fails. -/
theorem capEnrichedAtFixedFacts :
    wStep u s₁ (.use rWhy) = some s₂ ∧
    s₂.facts = s₁.facts ∧
    s₂.offers = s₁.offers ∧
    StaticEq obsCore s₁ s₂ ∧
    FactCapEnriched u s₁ s₂ ∧
    ¬ ObsBehavEq u obsFacts s₁ s₂ := by
  have hstep : wStep u s₁ (.use rWhy) = some s₂ := by decide
  have hext : WExtends s₁ s₂ := wGrows (wChecked.mp hstep)
  let xs : List WAct := [.offer "R_transfer", .use rTransfer]
  let t₂ : WState := ⟨["p_transfer", "p_known", "p_basis"], ["R_transfer", "R_why"], [rTransfer, rWhy]⟩
  have hfail : wRun u s₁ xs = none := by decide
  have hok : wRun u s₂ xs = some t₂ := by decide
  refine ⟨hstep, rfl, rfl, rfl, ⟨wExtends_factCapLe hext, xs, t₂, "p_transfer", hfail, hok, by decide, by decide⟩, ?_⟩
  intro hbeq
  have hx := hbeq xs
  rw [hfail, hok] at hx
  cases hx

end CapExample

/-! ### Coarse-Observer Separation Counterexample -/

namespace SeparationExample
def ev : List String := ["ev"]
def cPack : Cert := ⟨"c_pack", .verified, ev, []⟩
def cFit : Cert := ⟨"c_fit", .verified, ev, []⟩
def cLoad : Cert := ⟨"c_load", .verified, ev, []⟩
def cCacheBudget : Cert := ⟨"c_cache_budget", .verified, ev, []⟩

def rFitWhy : WRule := ⟨⟨"R_why", .verified, ev, []⟩, .motivates, ["c_fit"], [], "c_pack"⟩
def rLoadWhy : WRule := ⟨⟨"R_why2", .verified, ev, []⟩, .motivates, ["c_load"], [], "c_pack"⟩
def rBudget : WRule :=
  ⟨⟨"R_budget", .verified, ev, []⟩, .entails, [], [.explainsFrom "c_pack" "c_fit"], "c_cache_budget"⟩

def u : WTheory := ⟨[cPack, cFit, cLoad, cCacheBudget], [rFitWhy, rLoadWhy, rBudget], ev, []⟩

def sFit : WState := ⟨["c_pack", "c_fit", "c_load"], ["R_why", "R_why2"], [rFitWhy]⟩
def sLoad : WState := ⟨["c_pack", "c_fit", "c_load"], ["R_why", "R_why2"], [rLoadWhy]⟩

/-- `sFit` and `sLoad` have identical `facts`, identical `offers`, and identical `obsWhy`
    (both explain exactly `"c_pack"`), yet a typed continuation using `explainsFrom`
    separates them on `obsFacts`. -/
theorem coarseObserverSeparation :
    StaticEq obsCore sFit sLoad ∧
    StaticEq obsWhy sFit sLoad ∧
    ¬ ObsBehavEq u obsFacts sFit sLoad := by
  refine ⟨rfl, ?_, ?_⟩
  · funext p
    apply propext
    simp [obsWhy, sFit, sLoad, rFitWhy, rLoadWhy, Kind.explains]
  · intro hbeq
    let xs : List WAct := [.offer "R_budget", .use rBudget]
    have hx := hbeq xs
    have h₁ : (wRun u sFit xs).isSome = true := by decide
    have h₂ : wRun u sLoad xs = none := by decide
    rw [h₂] at hx
    cases hrun : wRun u sFit xs with
    | none => simp [hrun] at h₁
    | some _ => simp [hrun] at hx

end SeparationExample

/-! ### Precise Limitation: Non-Monotone Witness Requirements Break Left-Regularity -/

namespace NonMonotoneCounterexample

/-- Toy step function adding a single negative witness check:
    rule `rNeg` succeeds only when NO witness for `"a"` is in `used`. -/
inductive ToyAct where
  | useNeg   -- requires "a" ∈ facts and "W_exp" ∉ used; adds "b"
  | useExp   -- requires "a" ∈ facts; adds witness "W_exp"
  deriving DecidableEq

structure ToyState where
  facts : List String
  used : List String
  deriving DecidableEq

def toyStep (s : ToyState) : ToyAct → Option ToyState
  | .useNeg =>
      if "a" ∈ s.facts && !("W_exp" ∈ s.used) then
        some { s with facts := add "b" s.facts, used := add "W_neg" s.used }
      else none
  | .useExp =>
      if "a" ∈ s.facts then
        some { s with used := add "W_exp" s.used }
      else none

def toyRun (s : ToyState) : List ToyAct → Option ToyState
  | [] => some s
  | a :: xs => (toyStep s a).bind fun t => toyRun t xs

/-- Adding a negative witness requirement (`"W_exp" ∉ used`) breaks left-regularity
    `xyx = xy`: `[useNeg, useExp]` succeeds from `s₀`, whereas `[useNeg, useExp, useNeg]`
    fails because `useExp` invalidated `useNeg`'s precondition. -/
theorem nonMonotoneBreaksLeftRegular :
    let s₀ : ToyState := ⟨["a"], []⟩
    let xs : List ToyAct := [.useNeg]
    let ys : List ToyAct := [.useExp]
    (toyRun s₀ (xs ++ ys)).isSome = true ∧
    toyRun s₀ (xs ++ ys ++ xs) = none := by
  decide

end NonMonotoneCounterexample

end Dens.Witness
