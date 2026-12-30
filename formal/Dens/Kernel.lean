import Lean

/- The meaning of a claim ID, and whether its evidence suffices, are parameters.
   A warrant names a source in U and any assumptions needed in this run. -/
namespace Dens
open Lean

inductive Kind where
  | entails | evidences | causes | mechanism | history | constrains | enables
  | motivates | counterfactual | contrasts | cooccurs
  deriving DecidableEq, Repr, FromJson, ToJson

def Kind.explains : Kind → Bool
  | .entails | .causes | .mechanism | .history | .constrains | .enables | .motivates => true
  | _ => false

inductive Status where
  | verified | supported | modelled | conditional | hypothesis | unsupported | contradicted
  deriving DecidableEq, Repr, FromJson, ToJson

structure Cert where
  id : String
  status : Status
  evidence : List String
  scope : List String
  deriving DecidableEq, Repr, FromJson, ToJson

structure Rule where
  cert : Cert
  kind : Kind
  premises : List String
  conclusion : String
  deriving DecidableEq, Repr, FromJson, ToJson

structure Theory where
  facts : List Cert
  rules : List Rule
  sources : List String
  assumptions : List String
  deriving FromJson, ToJson

def Theory.permits (u : Theory) (c : Cert) : Bool :=
  !c.evidence.isEmpty && c.evidence.all (· ∈ u.sources) &&
  c.scope.all (· ∈ u.assumptions) &&
  match c.status with
  | .verified | .supported => true
  | .modelled | .conditional => !c.scope.isEmpty
  | _ => false

def Theory.admitFact (u : Theory) (p : String) : Bool :=
  u.facts.any fun c => c.id == p && u.permits c

def Theory.admitRule (u : Theory) (r : Rule) : Bool :=
  decide (r ∈ u.rules) && u.permits r.cert && !r.premises.isEmpty &&
  r.premises.all u.admitFact && u.admitFact r.conclusion

structure State where
  facts : List String := []
  offers : List String := []
  used : List Rule := []
  deriving DecidableEq, Repr, ToJson

inductive Act where
  | give (p : String)
  | offer (id : String)
  | use (r : Rule)
  deriving DecidableEq, Repr, FromJson, ToJson

def add {α} [DecidableEq α] (x : α) (xs : List α) :=
  if x ∈ xs then xs else x :: xs

@[simp] theorem mem_add {α} [DecidableEq α] {a b : α} {xs : List α} :
    a ∈ add b xs ↔ a = b ∨ a ∈ xs := by
  unfold add
  split <;> simp_all <;> grind

def ready (u : Theory) (s : State) (r : Rule) : Bool :=
  u.admitRule r && decide (r.cert.id ∈ s.offers) &&
  r.premises.all (· ∈ s.facts) &&
  (r.kind == .entails || decide (r.conclusion ∈ s.facts))

def step (u : Theory) (s : State) : Act → Option State
  | .give p => if u.admitFact p then some {s with facts := add p s.facts} else none
  | .offer id => if u.rules.any (·.cert.id == id) then
      some {s with offers := add id s.offers} else none
  | .use r => if ready u s r then
      some {s with facts := add r.conclusion s.facts, used := add r s.used} else none

def run (u : Theory) (s : State) : List Act → Option State
  | [] => some s
  | a :: tail => (step u s a).bind fun t => run u t tail

/-- A context-indexed typing judgment. A rule can be mentioned before its
    premises. Applying it must exhibit its complete record from the theory. -/
inductive HasType (u : Theory) (s : State) : Act → State → Prop where
  | give {p} (h : u.admitFact p) :
    HasType u s (.give p) {s with facts := add p s.facts}
  | offer {id} (h : u.rules.any (·.cert.id == id)) :
    HasType u s (.offer id) {s with offers := add id s.offers}
  | use {r} (h : u.admitRule r) (o : r.cert.id ∈ s.offers)
      (ps : ∀ p ∈ r.premises, p ∈ s.facts)
      (mode : r.kind = .entails ∨ r.conclusion ∈ s.facts) :
    HasType u s (.use r) {s with facts := add r.conclusion s.facts, used := add r s.used}

theorem checked {u s a t} : step u s a = some t ↔ HasType u s a t := by
  constructor
  · cases a <;> simp only [step] <;> split <;> rename_i h <;> intro he <;>
      cases he
    · exact .give h
    · exact .offer h
    · simp [ready] at h
      exact .use h.1.1.1 h.1.1.2 h.1.2 h.2
  · intro h
    cases h <;> simp_all [step, ready]

/-- External interpretation of propositions. No assumption that causes,
    observations or motives are deductively valid implications. -/
structure Model (u : Theory) where
  holds : String → Prop
  sound : ∀ r, u.admitRule r → r.kind = .entails →
    (∀ p ∈ r.premises, holds p) → holds r.conclusion

def Valid (u : Theory) (s : State) : Prop :=
  (∀ p ∈ s.facts, u.admitFact p = true) ∧
  (∀ r ∈ s.used, u.admitRule r = true ∧ r.cert.id ∈ s.offers ∧
    (∀ p ∈ r.premises, p ∈ s.facts) ∧ r.conclusion ∈ s.facts)

def Extends (s t : State) : Prop :=
  s.facts ⊆ t.facts ∧ s.offers ⊆ t.offers ∧ s.used ⊆ t.used

theorem grows {u s a t} (h : HasType u s a t) : Extends s t := by
  cases h <;> simp [Extends, List.subset_def] <;> intros <;> simp_all

theorem preserves {u s a t} (h : HasType u s a t) (v : Valid u s) : Valid u t := by
  have ⟨f,o,_⟩ := grows h
  rcases v with ⟨known, old⟩
  constructor
  · cases h with
    | offer => exact known
    | give hp =>
      intro x hx
      rcases mem_add.mp hx with rfl | rest
      · exact hp
      · exact known x rest
    | use hr _ _ _ =>
      simp only [Theory.admitRule, Bool.and_eq_true] at hr
      intro x hx
      rcases mem_add.mp hx with rfl | rest
      · exact hr.2
      · exact known x rest
  · have prior : ∀ r ∈ s.used, u.admitRule r = true ∧ r.cert.id ∈ t.offers ∧
        (∀ p ∈ r.premises, p ∈ t.facts) ∧ r.conclusion ∈ t.facts := by
      intro r hr
      obtain ⟨a,b,c,d⟩ := old r hr
      exact ⟨a, o b, fun p hp => f (c p hp), f d⟩
    cases h with
    | give | offer => exact prior
    | use hr ho ps _ =>
      intro r h
      rcases mem_add.mp h with rfl | h
      · exact ⟨hr, ho, fun p hp => f (ps p hp), mem_add.mpr (.inl rfl)⟩
      · exact prior r h

def TrueAt {u} (m : Model u) (s : State) := ∀ p ∈ s.facts, m.holds p

def Honest {u} (m : Model u) : Act → Prop
  | .give p => m.holds p
  | _ => True

theorem soundStep {u s a t} {m : Model u} (h : HasType u s a t)
    (v : TrueAt m s) (input : Honest m a) : TrueAt m t := by
  cases h with
  | offer => exact v
  | give =>
    intro p hp
    rcases mem_add.mp hp with rfl | h
    · exact input
    · exact v p h
  | @use r hr _ ps mode =>
    intro p hp
    rcases mem_add.mp hp with rfl | h
    · rcases mode with e | old
      · exact m.sound r hr e fun x hx => v x (ps x hx)
      · exact v _ old
    · exact v p h

end Dens
