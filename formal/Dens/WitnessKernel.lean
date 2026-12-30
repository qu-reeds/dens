import Dens.Kernel
import Dens.Effects

/-!
# Witness-Dependent Typed Derivation Kernel (`Dens.Witness`)

Extends PR #3's kernel so that explanatory witnesses in `s.used` can serve as typed
premises (`witnessPremises : List WReq`) in further derivations — including derivations
that introduce brand-new accepted facts via `.entails`.

Key design choices:
- Every witness requirement `WReq` is decidable and **monotone** in `s.used` (it asks
  for the existence of a matching witness in `s.used`, never for the absence of one).
- Semantic soundness (`WModel`) interprets both propositions (`holds`) and justified
  witnesses (`wHolds`), discharging each step's obligation without treating non-entailment
  links as truth-preserving implications.
- PR #3's `Dens.Kernel` embeds conservatively as the `witnessPremises = []` fragment
  (`embed_step`, `embed_run`).
- Because `WReq.sat` is monotone, replay (`wReplay`), left-regularity (`wLeftRegular`),
  and idempotence (`wIdempotent`) all survive.
-/

namespace Dens.Witness
open Lean

/-- Typed requirements on previously constructed witnesses in `s.used`.
    Each constructor is an existential query over `s.used`, hence monotone. -/
inductive WReq where
  | hasRule (id : String)
  | explains (claim : String)
  | explainsFrom (claim : String) (premise : String)
  | explainsAvoid (claim : String) (avoid : String)
  deriving DecidableEq, Repr, FromJson, ToJson

structure WRule where
  cert : Cert
  kind : Kind
  premises : List String
  witnessPremises : List WReq := []
  conclusion : String
  deriving DecidableEq, Repr, FromJson, ToJson

def WReq.matchesRule (req : WReq) (w : WRule) : Bool :=
  match req with
  | .hasRule id => w.cert.id == id
  | .explains claim => w.kind.explains && w.conclusion == claim
  | .explainsFrom claim prem =>
      w.kind.explains && w.conclusion == claim && decide (prem ∈ w.premises)
  | .explainsAvoid claim avoid =>
      w.kind.explains && w.conclusion == claim && decide (avoid ∉ w.premises)

def WReq.sat (used : List WRule) (req : WReq) : Bool :=
  used.any (req.matchesRule ·)

theorem WReq.sat_iff {used : List WRule} {req : WReq} :
    req.sat used = true ↔ ∃ w ∈ used, req.matchesRule w = true := by
  simp [WReq.sat, List.any_eq_true]

theorem WReq.sat_mono {u₁ u₂ : List WRule} {req : WReq}
    (sub : u₁ ⊆ u₂) (h : req.sat u₁ = true) : req.sat u₂ = true := by
  obtain ⟨w, hw, hm⟩ := WReq.sat_iff.mp h
  exact WReq.sat_iff.mpr ⟨w, sub hw, hm⟩

structure WTheory where
  facts : List Cert
  rules : List WRule
  sources : List String
  assumptions : List String
  deriving FromJson, ToJson

def WTheory.permits (u : WTheory) (c : Cert) : Bool :=
  !c.evidence.isEmpty && c.evidence.all (· ∈ u.sources) &&
  c.scope.all (· ∈ u.assumptions) &&
  match c.status with
  | .verified | .supported => true
  | .modelled | .conditional => !c.scope.isEmpty
  | _ => false

def WTheory.admitFact (u : WTheory) (p : String) : Bool :=
  u.facts.any fun c => c.id == p && u.permits c

def WTheory.admitRule (u : WTheory) (r : WRule) : Bool :=
  decide (r ∈ u.rules) && u.permits r.cert &&
  !(r.premises.isEmpty && r.witnessPremises.isEmpty) &&
  r.premises.all u.admitFact && u.admitFact r.conclusion

structure WState where
  facts : List String := []
  offers : List String := []
  used : List WRule := []
  deriving DecidableEq, Repr, ToJson

inductive WAct where
  | give (p : String)
  | offer (id : String)
  | use (r : WRule)
  deriving DecidableEq, Repr, FromJson, ToJson

def wReady (u : WTheory) (s : WState) (r : WRule) : Bool :=
  u.admitRule r && decide (r.cert.id ∈ s.offers) &&
  r.premises.all (· ∈ s.facts) &&
  r.witnessPremises.all (fun req => req.sat s.used) &&
  (r.kind == .entails || decide (r.conclusion ∈ s.facts))

def wStep (u : WTheory) (s : WState) : WAct → Option WState
  | .give p => if u.admitFact p then some {s with facts := add p s.facts} else none
  | .offer id => if u.rules.any (·.cert.id == id) then
      some {s with offers := add id s.offers} else none
  | .use r => if wReady u s r then
      some {s with facts := add r.conclusion s.facts, used := add r s.used} else none

def wRun (u : WTheory) (s : WState) : List WAct → Option WState
  | [] => some s
  | a :: tail => (wStep u s a).bind fun t => wRun u t tail

theorem wRun_append (u s xs ys) :
    wRun u s (xs ++ ys) = (wRun u s xs).bind (fun t => wRun u t ys) := by
  induction xs generalizing s with
  | nil => rfl
  | cons a xs ih => simp [wRun, ih, Option.bind_assoc]

/-- Context-indexed typing judgment with witness premises. -/
inductive WHasType (u : WTheory) (s : WState) : WAct → WState → Prop where
  | give {p} (h : u.admitFact p) :
    WHasType u s (.give p) {s with facts := add p s.facts}
  | offer {id} (h : u.rules.any (·.cert.id == id)) :
    WHasType u s (.offer id) {s with offers := add id s.offers}
  | use {r} (h : u.admitRule r) (o : r.cert.id ∈ s.offers)
      (ps : ∀ p ∈ r.premises, p ∈ s.facts)
      (ws : ∀ req ∈ r.witnessPremises, ∃ w ∈ s.used, req.matchesRule w = true)
      (mode : r.kind = .entails ∨ r.conclusion ∈ s.facts) :
    WHasType u s (.use r) {s with facts := add r.conclusion s.facts, used := add r s.used}

theorem wChecked {u s a t} : wStep u s a = some t ↔ WHasType u s a t := by
  constructor
  · cases a <;> simp only [wStep] <;> split <;> rename_i h <;> intro he <;> cases he
    · exact .give h
    · exact .offer h
    · simp only [wReady, Bool.and_eq_true, decide_eq_true_eq, List.all_eq_true,
        Bool.or_eq_true, beq_iff_eq, WReq.sat_iff] at h
      exact .use h.1.1.1.1 h.1.1.1.2 h.1.1.2 h.1.2 h.2
  · intro h
    cases h with
    | give hp => simp [wStep, hp]
    | offer ho => simp [wStep, ho]
    | @use r hr ho ps ws mode =>
      have hready : wReady u s r = true := by
        simp only [wReady, Bool.and_eq_true, decide_eq_true_eq, List.all_eq_true,
          Bool.or_eq_true, beq_iff_eq, WReq.sat_iff]
        exact ⟨⟨⟨⟨hr, ho⟩, ps⟩, ws⟩, mode⟩
      simp [wStep, hready]

def WExtends (s t : WState) : Prop :=
  s.facts ⊆ t.facts ∧ s.offers ⊆ t.offers ∧ s.used ⊆ t.used

theorem wExtendsRefl (s : WState) : WExtends s s :=
  ⟨fun _ h => h, fun _ h => h, fun _ h => h⟩

theorem wExtendsTrans {a b c} (h : WExtends a b) (k : WExtends b c) : WExtends a c :=
  ⟨fun _ x => k.1 (h.1 x), fun _ x => k.2.1 (h.2.1 x), fun _ x => k.2.2 (h.2.2 x)⟩

theorem wGrows {u s a t} (h : WHasType u s a t) : WExtends s t := by
  cases h <;> simp [WExtends, List.subset_def] <;> intros <;> simp_all

theorem wRunGrows {u s xs t} (h : wRun u s xs = some t) : WExtends s t := by
  induction xs generalizing s with
  | nil => simp [wRun] at h; subst t; exact wExtendsRefl s
  | cons a xs ih =>
    obtain ⟨_, ha, hx⟩ := Option.bind_eq_some.mp h
    exact wExtendsTrans (wGrows (wChecked.mp ha)) (ih hx)

def WValid (u : WTheory) (s : WState) : Prop :=
  (∀ p ∈ s.facts, u.admitFact p = true) ∧
  (∀ r ∈ s.used, u.admitRule r = true ∧ r.cert.id ∈ s.offers ∧
    (∀ p ∈ r.premises, p ∈ s.facts) ∧
    (∀ req ∈ r.witnessPremises, ∃ w ∈ s.used, req.matchesRule w = true) ∧
    r.conclusion ∈ s.facts)

theorem wPreserves {u s a t} (h : WHasType u s a t) (v : WValid u s) : WValid u t := by
  have ⟨f, o, wsub⟩ := wGrows h
  rcases v with ⟨known, old⟩
  constructor
  · cases h with
    | offer => exact known
    | give hp =>
      intro x hx
      rcases mem_add.mp hx with rfl | rest
      · exact hp
      · exact known x rest
    | use hr _ _ _ _ =>
      simp only [WTheory.admitRule, Bool.and_eq_true] at hr
      intro x hx
      rcases mem_add.mp hx with rfl | rest
      · exact hr.2
      · exact known x rest
  · have prior : ∀ r ∈ s.used, u.admitRule r = true ∧ r.cert.id ∈ t.offers ∧
        (∀ p ∈ r.premises, p ∈ t.facts) ∧
        (∀ req ∈ r.witnessPremises, ∃ w ∈ t.used, req.matchesRule w = true) ∧
        r.conclusion ∈ t.facts := by
      intro r hr
      obtain ⟨a', b', c', ws', d'⟩ := old r hr
      refine ⟨a', o b', fun p hp => f (c' p hp), fun req hreq => ?_, f d'⟩
      obtain ⟨w, hw, hm⟩ := ws' req hreq
      exact ⟨w, wsub hw, hm⟩
    cases h with
    | give | offer => exact prior
    | use hr ho ps ws _ =>
      intro r hr'
      rcases mem_add.mp hr' with rfl | h'
      · refine ⟨hr, ho, fun p hp => f (ps p hp), fun req hreq => ?_, mem_add.mpr (.inl rfl)⟩
        obtain ⟨w, hw, hm⟩ := ws req hreq
        exact ⟨w, wsub hw, hm⟩
      · exact prior r h'

theorem wInvariant {u s xs t} (h : wRun u s xs = some t) (v : WValid u s) :
    WValid u t ∧ WExtends s t := by
  induction xs generalizing s with
  | nil =>
    simp [wRun] at h; subst t
    exact ⟨v, wExtendsRefl s⟩
  | cons a xs ih =>
    obtain ⟨m, ha, ht⟩ := Option.bind_eq_some.mp h
    have hm := wChecked.mp ha
    obtain ⟨v', ext'⟩ := ih ht (wPreserves hm v)
    exact ⟨v', wExtendsTrans (wGrows hm) ext'⟩

/-! ### Semantic Soundness for Witness-Dependent Derivations -/

/-- A witness-aware semantic model interprets both propositions (`holds`) and
    admitted witnesses (`wHolds`). A witness premise is semantically satisfied when
    there exists an admitted, semantically valid witness matching the requirement. -/
structure WModel (u : WTheory) where
  holds : String → Prop
  wHolds : WRule → Prop
  entailsSound : ∀ r, u.admitRule r = true → r.kind = .entails →
    (∀ p ∈ r.premises, holds p) →
    (∀ req ∈ r.witnessPremises, ∃ w, u.admitRule w = true ∧ wHolds w ∧ req.matchesRule w = true) →
    holds r.conclusion
  witnessSound : ∀ r, u.admitRule r = true →
    (∀ p ∈ r.premises, holds p) →
    (∀ req ∈ r.witnessPremises, ∃ w, u.admitRule w = true ∧ wHolds w ∧ req.matchesRule w = true) →
    (r.kind = .entails ∨ holds r.conclusion) →
    wHolds r

def WTrueAt {u} (m : WModel u) (s : WState) : Prop :=
  (∀ p ∈ s.facts, m.holds p) ∧ (∀ w ∈ s.used, u.admitRule w = true ∧ m.wHolds w)

def WHonest {u} (m : WModel u) : WAct → Prop
  | .give p => m.holds p
  | _ => True

theorem wSoundStep {u s a t} {m : WModel u} (h : WHasType u s a t)
    (v : WTrueAt m s) (input : WHonest m a) : WTrueAt m t := by
  cases h with
  | offer => exact v
  | give =>
    refine ⟨fun p hp => ?_, v.2⟩
    rcases mem_add.mp hp with rfl | h
    · exact input
    · exact v.1 p h
  | @use r hr _ ps ws mode =>
    have hps : ∀ p ∈ r.premises, m.holds p := fun p hp => v.1 p (ps p hp)
    have hws : ∀ req ∈ r.witnessPremises,
        ∃ w, u.admitRule w = true ∧ m.wHolds w ∧ req.matchesRule w = true := by
      intro req hreq
      obtain ⟨w, hw, hm⟩ := ws req hreq
      obtain ⟨hadm, hwh⟩ := v.2 w hw
      exact ⟨w, hadm, hwh, hm⟩
    have hmode : r.kind = .entails ∨ m.holds r.conclusion := mode.imp_right (v.1 _)
    constructor
    · intro p hp
      rcases mem_add.mp hp with rfl | h
      · rcases mode with e | old
        · exact m.entailsSound r hr e hps hws
        · exact v.1 _ old
      · exact v.1 p h
    · intro w hw
      rcases mem_add.mp hw with rfl | h
      · exact ⟨hr, m.witnessSound w hr hps hws hmode⟩
      · exact v.2 w h

theorem wSound {u s xs t} {m : WModel u} (h : wRun u s xs = some t)
    (v : WTrueAt m s) (given : ∀ a ∈ xs, WHonest m a) : WTrueAt m t := by
  induction xs generalizing s with
  | nil => simp [wRun] at h; exact h ▸ v
  | cons a xs ih =>
    obtain ⟨mid, ha, ht⟩ := Option.bind_eq_some.mp h
    exact ih ht (wSoundStep (wChecked.mp ha) v (given a (by simp)))
      (fun b hb => given b (by simp [hb]))

/-! ### Denotational Semantics, Replay, and Left-Regularity -/

def wDenote (u : WTheory) : List WAct → Rel WState
  | [] => Rel.one
  | a :: xs => Rel.seq (fun s => WHasType u s a) (wDenote u xs)

theorem wAdequacy {u s xs t} : wDenote u xs s t ↔ wRun u s xs = some t := by
  induction xs generalizing s with
  | nil => simp [wDenote, Rel.one, wRun]
  | cons a xs ih => simp only [wDenote, Rel.seq, wRun, Option.bind_eq_some, wChecked, ih]

theorem wCompose (u xs ys) :
    wDenote u (xs ++ ys) = Rel.seq (wDenote u xs) (wDenote u ys) := by
  funext s t
  simp only [Rel.seq, wAdequacy, wRun_append, Option.bind_eq_some]

/-- Monotonicity of `wReady` under state extension. -/
theorem wReady_mono {u s v r} (e : WExtends s v) (h : wReady u s r = true) :
    wReady u v r = true := by
  simp only [wReady, Bool.and_eq_true, decide_eq_true_eq, List.all_eq_true,
    Bool.or_eq_true, beq_iff_eq] at h ⊢
  refine ⟨⟨⟨⟨h.1.1.1.1, e.2.1 h.1.1.1.2⟩, fun p hp => e.1 (h.1.1.2 p hp)⟩,
    fun req hreq => WReq.sat_mono e.2.2 (h.1.2 req hreq)⟩,
    h.2.imp_right (fun hx => e.1 hx)⟩

/-- Monotonicity of single-step and multi-step execution under `WExtends`. -/
theorem wStep_mono {u s a t v} (h : wStep u s a = some t) (e : WExtends s v) :
    ∃ v', wStep u v a = some v' ∧ WExtends t v' := by
  cases wChecked.mp h with
  | @give p hp =>
    refine ⟨{v with facts := add p v.facts}, by simp [wStep, hp], ?_⟩
    refine ⟨fun x hx => ?_, e.2.1, e.2.2⟩
    rcases mem_add.mp hx with rfl | hx
    · exact mem_add.mpr (.inl rfl)
    · exact mem_add.mpr (.inr (e.1 hx))
  | @offer id ho =>
    refine ⟨{v with offers := add id v.offers}, by simp [wStep, ho], ?_⟩
    refine ⟨e.1, fun i hi => ?_, e.2.2⟩
    rcases mem_add.mp hi with rfl | hi
    · exact mem_add.mpr (.inl rfl)
    · exact mem_add.mpr (.inr (e.2.1 hi))
  | @use r hr ho ps ws mode =>
    have hr' : wReady u s r = true := by
      simp only [wReady, Bool.and_eq_true, decide_eq_true_eq, List.all_eq_true,
        Bool.or_eq_true, beq_iff_eq, WReq.sat_iff]
      exact ⟨⟨⟨⟨hr, ho⟩, ps⟩, ws⟩, mode⟩
    have hv : wReady u v r = true := wReady_mono e hr'
    refine ⟨{v with facts := add r.conclusion v.facts, used := add r v.used},
      by simp [wStep, hv], ?_⟩
    refine ⟨fun x hx => ?_, e.2.1, fun w hw => ?_⟩
    · rcases mem_add.mp hx with rfl | hx
      · exact mem_add.mpr (.inl rfl)
      · exact mem_add.mpr (.inr (e.1 hx))
    · rcases mem_add.mp hw with rfl | hw
      · exact mem_add.mpr (.inl rfl)
      · exact mem_add.mpr (.inr (e.2.2 hw))

theorem wRun_mono {u s xs t v} (h : wRun u s xs = some t) (e : WExtends s v) :
    ∃ v', wRun u v xs = some v' ∧ WExtends t v' := by
  induction xs generalizing s v with
  | nil =>
    simp [wRun] at h; subst t
    exact ⟨v, rfl, e⟩
  | cons a xs ih =>
    obtain ⟨m, ha, hx⟩ := Option.bind_eq_some.mp h
    obtain ⟨mv, hmv, em⟩ := wStep_mono ha e
    obtain ⟨v', hv', ev⟩ := ih hx em
    exact ⟨v', by simp [wRun, hmv, hv'], ev⟩

theorem wReplayStep {u s a t v} (h : WHasType u s a t) (e : WExtends t v) :
    wStep u v a = some v := by
  have g := wExtendsTrans (wGrows h) e
  cases h with
  | @give p hp =>
    have mem : p ∈ v.facts := e.1 (mem_add.mpr (.inl rfl))
    simp [wStep, hp, add, mem]
  | @offer id ho =>
    have mem : id ∈ v.offers := e.2.1 (mem_add.mpr (.inl rfl))
    simp only [wStep, ho, if_true, add, mem]
  | @use r hr ho ps ws _ =>
    have hf : r.conclusion ∈ v.facts := e.1 (mem_add.mpr (.inl rfl))
    have hw : r ∈ v.used := e.2.2 (mem_add.mpr (.inl rfl))
    have av : wReady u v r = true := by
      simp only [wReady, Bool.and_eq_true, decide_eq_true_eq, List.all_eq_true,
        Bool.or_eq_true, beq_iff_eq, WReq.sat_iff]
      refine ⟨⟨⟨⟨hr, g.2.1 ho⟩, fun x hx => g.1 (ps x hx)⟩, fun req hreq => ?_⟩, .inr hf⟩
      obtain ⟨w, hw', hm⟩ := ws req hreq
      exact ⟨w, g.2.2 hw', hm⟩
    simp [wStep, av, add, hf, hw]

theorem wReplay {u s xs t v} (h : wRun u s xs = some t) (e : WExtends t v) :
    wRun u v xs = some v := by
  induction xs generalizing s with
  | nil => rfl
  | cons a xs ih =>
    obtain ⟨_, ha, hx⟩ := Option.bind_eq_some.mp h
    have first := wReplayStep (wChecked.mp ha) (wExtendsTrans (wRunGrows hx) e)
    simp [wRun, first, ih hx]

/-- Monotone witness-dependent passages still form a left regular band with identity. -/
theorem wLeftRegular (u xs ys) : wDenote u (xs ++ ys ++ xs) = wDenote u (xs ++ ys) := by
  funext s t
  simp only [wAdequacy, wRun_append, Option.bind_eq_some]
  apply propext
  constructor
  · rintro ⟨_, ⟨m, h, k⟩, l⟩
    rw [wReplay h (wRunGrows k)] at l
    cases l
    exact ⟨m, h, k⟩
  · rintro ⟨m, h, k⟩
    exact ⟨t, ⟨m, h, k⟩, wReplay h (wRunGrows k)⟩

theorem wIdempotent (u xs) : Rel.seq (wDenote u xs) (wDenote u xs) = wDenote u xs := by
  rw [← wCompose]
  simpa using wLeftRegular u xs []

/-! ### Conservative Embedding of PR #3's Kernel -/

def WRule.ofRule (r : Rule) : WRule :=
  ⟨r.cert, r.kind, r.premises, [], r.conclusion⟩

def WTheory.ofTheory (u : Theory) : WTheory :=
  ⟨u.facts, u.rules.map WRule.ofRule, u.sources, u.assumptions⟩

def WState.ofState (s : State) : WState :=
  ⟨s.facts, s.offers, s.used.map WRule.ofRule⟩

def WAct.ofAct : Act → WAct
  | .give p => .give p
  | .offer id => .offer id
  | .use r => .use (WRule.ofRule r)

private theorem ofRule_inj {r₁ r₂ : Rule} (h : WRule.ofRule r₁ = WRule.ofRule r₂) : r₁ = r₂ := by
  cases r₁; cases r₂; simp [WRule.ofRule] at h
  obtain ⟨h1, h2, h3, h4⟩ := h; subst h1; subst h2; subst h3; subst h4; rfl

private theorem mem_map_ofRule {r : Rule} {rs : List Rule} :
    WRule.ofRule r ∈ rs.map WRule.ofRule ↔ r ∈ rs := by
  constructor
  · intro h
    obtain ⟨r', hr', heq⟩ := List.mem_map.mp h
    rw [← ofRule_inj heq]; exact hr'
  · exact List.mem_map_of_mem

private theorem add_map_ofRule (r : Rule) (rs : List Rule) :
    add (WRule.ofRule r) (rs.map WRule.ofRule) = (add r rs).map WRule.ofRule := by
  unfold add
  by_cases h : r ∈ rs
  · have h' : WRule.ofRule r ∈ rs.map WRule.ofRule := mem_map_ofRule.mpr h
    simp [h, h']
  · have h' : WRule.ofRule r ∉ rs.map WRule.ofRule := fun k => h (mem_map_ofRule.mp k)
    simp [h, h']

theorem embed_ready (u : Theory) (s : State) (r : Rule) :
    wReady (WTheory.ofTheory u) (WState.ofState s) (WRule.ofRule r) = ready u s r := by
  have hp : (WTheory.ofTheory u).permits = u.permits := rfl
  have hf : (WTheory.ofTheory u).admitFact = u.admitFact := rfl
  have hr : (WTheory.ofTheory u).admitRule (WRule.ofRule r) = u.admitRule r := by
    unfold WTheory.admitRule Theory.admitRule
    rw [hp, hf]
    have hm : decide (WRule.ofRule r ∈ (WTheory.ofTheory u).rules) = decide (r ∈ u.rules) := by
      apply Bool.eq_iff_iff.mpr
      simp [WTheory.ofTheory, mem_map_ofRule]
    rw [hm]
    simp [WRule.ofRule]
  unfold wReady ready
  rw [hr]
  simp [WState.ofState, WRule.ofRule]

theorem embed_step (u : Theory) (s : State) (a : Act) :
    wStep (WTheory.ofTheory u) (WState.ofState s) (WAct.ofAct a) =
      (step u s a).map WState.ofState := by
  cases a with
  | give p =>
    have hf : (WTheory.ofTheory u).admitFact p = u.admitFact p := rfl
    simp only [WAct.ofAct, wStep, step, hf, WState.ofState]
    split <;> rfl
  | offer id =>
    have ho : (WTheory.ofTheory u).rules.any (·.cert.id == id) =
        u.rules.any (·.cert.id == id) := by
      simp [WTheory.ofTheory, List.any_map, Function.comp_def, WRule.ofRule]
    simp only [WAct.ofAct, wStep, step, ho, WState.ofState]
    split <;> rfl
  | use r =>
    simp only [WAct.ofAct, wStep, step, embed_ready]
    split
    · simp only [Option.map_some', WState.ofState, add_map_ofRule]; rfl
    · rfl

theorem embed_run (u : Theory) (s : State) (xs : List Act) :
    wRun (WTheory.ofTheory u) (WState.ofState s) (xs.map WAct.ofAct) =
      (run u s xs).map WState.ofState := by
  induction xs generalizing s with
  | nil => rfl
  | cons a xs ih =>
    simp only [List.map_cons, wRun, run, embed_step]
    cases step u s a with
    | none => rfl
    | some mid => simpa using ih mid

end Dens.Witness
