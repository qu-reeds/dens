import Dens.Bound
import Dens.Effects

/-!
# Typed separation of persistent grounded knowledge, current focus, and retrieval

Persistent grounded knowledge stays in `Dens.State` (`facts`, `offers`, `used`).
Current working focus `focus : List String` is a bounded, duplicate-free,
most-recent-first buffer of currently active claim IDs (`focus ⊆ store.facts`,
`focus.length ≤ cap`).

Retrieval brings persistently grounded claims into derivations either:
- implicitly by paying a finite retrieval cost `costFn : String → Nat` bounded
  by a per-step retrieval budget `budget : Nat` (in-focus claims cost `0`), or
- explicitly via a callback action `FocusAct.recall p`, which requires
  `p ∈ store.facts` (so callbacks cannot fabricate ungrounded facts) and
  promotes `p` to the front of `focus` without altering `store`.
-/

namespace Dens
open Lean

abbrev CostFn := String → Nat

/-- Bounded LRU move-to-front update of working focus. -/
def promote (cap : Nat) (x : String) (f : List String) : List String :=
  (x :: f.erase x).take cap

/-- Required claim IDs for a rule use (deduplicated so repeated premises are
    not double-charged for retrieval). -/
def reqFacts (r : Rule) : List String :=
  (if r.kind == .entails then r.premises else r.conclusion :: r.premises).eraseDups

/-- Sum of retrieval costs for required facts not currently in focus. -/
def retrievalCost (costFn : CostFn) (focus : List String) (r : Rule) : Nat :=
  (reqFacts r).foldl (fun acc p => if p ∈ focus then acc else acc + costFn p) 0

structure FocusState where
  store : State := {}
  focus : List String := []
  deriving DecidableEq, Repr, ToJson

inductive FocusAct where
  | give (p : String)
  | offer (id : String)
  | recall (p : String)
  | use (r : Rule)
  deriving DecidableEq, Repr, FromJson, ToJson

/-- Erase focus-only callbacks to obtain the underlying kernel action stream. -/
def eraseActs : List FocusAct → List Act
  | [] => []
  | .give p :: xs => .give p :: eraseActs xs
  | .offer id :: xs => .offer id :: eraseActs xs
  | .recall _ :: xs => eraseActs xs
  | .use r :: xs => .use r :: eraseActs xs

theorem eraseActs_append (xs ys : List FocusAct) :
    eraseActs (xs ++ ys) = eraseActs xs ++ eraseActs ys := by
  induction xs with
  | nil => rfl
  | cons a xs ih => cases a <;> simp [eraseActs, ih]

/-- Executable focus-and-retrieval transition. -/
def stepFocus (cap budget : Nat) (costFn : CostFn) (u : Theory) (s : FocusState) :
    FocusAct → Option FocusState
  | .give p =>
    if u.admitFact p then
      some ⟨{s.store with facts := add p s.store.facts}, promote cap p s.focus⟩
    else none
  | .offer id =>
    if u.rules.any (·.cert.id == id) then
      some ⟨{s.store with offers := add id s.store.offers}, s.focus⟩
    else none
  | .recall p =>
    if p ∈ s.store.facts then
      some ⟨s.store, promote cap p s.focus⟩
    else none
  | .use r =>
    if ready u s.store r && decide (retrievalCost costFn s.focus r ≤ budget) then
      some ⟨{s.store with facts := add r.conclusion s.store.facts, used := add r s.store.used},
            promote cap r.conclusion s.focus⟩
    else none

def runFocus (cap budget : Nat) (costFn : CostFn) (u : Theory) (s : FocusState) :
    List FocusAct → Option FocusState
  | [] => some s
  | a :: xs => (stepFocus cap budget costFn u s a).bind fun t =>
      runFocus cap budget costFn u t xs

theorem runFocus_append (cap budget : Nat) (costFn : CostFn) (u : Theory)
    (s : FocusState) (xs ys : List FocusAct) :
    runFocus cap budget costFn u s (xs ++ ys) =
      (runFocus cap budget costFn u s xs).bind fun t =>
        runFocus cap budget costFn u t ys := by
  induction xs generalizing s with
  | nil => rfl
  | cons a xs ih => simp [runFocus, ih, Option.bind_assoc]

/-- Context-indexed typing judgment for persistent store + bounded focus + retrieval. -/
inductive FocusHasType (cap budget : Nat) (costFn : CostFn) (u : Theory) (s : FocusState) :
    FocusAct → FocusState → Prop where
  | give {p} (h : u.admitFact p) :
    FocusHasType cap budget costFn u s (.give p)
      ⟨{s.store with facts := add p s.store.facts}, promote cap p s.focus⟩
  | offer {id} (h : u.rules.any (·.cert.id == id)) :
    FocusHasType cap budget costFn u s (.offer id)
      ⟨{s.store with offers := add id s.store.offers}, s.focus⟩
  | recall {p} (h : p ∈ s.store.facts) :
    FocusHasType cap budget costFn u s (.recall p)
      ⟨s.store, promote cap p s.focus⟩
  | use {r} (h : u.admitRule r) (o : r.cert.id ∈ s.store.offers)
      (ps : ∀ p ∈ r.premises, p ∈ s.store.facts)
      (mode : r.kind = .entails ∨ r.conclusion ∈ s.store.facts)
      (cost : retrievalCost costFn s.focus r ≤ budget) :
    FocusHasType cap budget costFn u s (.use r)
      ⟨{s.store with facts := add r.conclusion s.store.facts, used := add r s.store.used},
       promote cap r.conclusion s.focus⟩

theorem focusChecked {cap budget costFn u s a t} :
    stepFocus cap budget costFn u s a = some t ↔
      FocusHasType cap budget costFn u s a t := by
  constructor
  · cases a <;> simp only [stepFocus] <;> split <;> rename_i h <;> intro he <;> cases he
    · exact .give h
    · exact .offer h
    · exact .recall h
    · simp only [Bool.and_eq_true, decide_eq_true_eq] at h
      have hr := h.1
      simp only [ready, Bool.and_eq_true, decide_eq_true_eq, List.all_eq_true,
        Bool.or_eq_true, beq_iff_eq] at hr
      exact .use hr.1.1.1 hr.1.1.2 hr.1.2 hr.2 h.2
  · intro h
    cases h <;> simp_all [stepFocus, ready]

/-- Relational denotation of passages in the focus-and-retrieval semantics. -/
def denoteFocus (cap budget : Nat) (costFn : CostFn) (u : Theory) :
    List FocusAct → Rel FocusState
  | [] => Rel.one
  | a :: xs => Rel.seq (fun s => FocusHasType cap budget costFn u s a)
      (denoteFocus cap budget costFn u xs)

theorem focusAdequacy {cap budget costFn u s xs t} :
    denoteFocus cap budget costFn u xs s t ↔
      runFocus cap budget costFn u s xs = some t := by
  induction xs generalizing s with
  | nil => simp [denoteFocus, Rel.one, runFocus]
  | cons a xs ih =>
    simp only [denoteFocus, Rel.seq, runFocus, Option.bind_eq_some, focusChecked, ih]

theorem focusCompose (cap budget : Nat) (costFn : CostFn) (u : Theory)
    (xs ys : List FocusAct) :
    denoteFocus cap budget costFn u (xs ++ ys) =
      Rel.seq (denoteFocus cap budget costFn u xs) (denoteFocus cap budget costFn u ys) := by
  funext s t
  simp only [Rel.seq, focusAdequacy, runFocus_append, Option.bind_eq_some]

/-! ### Invariants and Soundness Relative to the Existing Kernel -/

def FocusInv (cap : Nat) (s : FocusState) : Prop :=
  (∀ x ∈ s.focus, x ∈ s.store.facts) ∧ s.focus.Nodup ∧ s.focus.length ≤ cap

theorem mem_promote_subset {cap x f y} (hy : y ∈ promote cap x f) :
    y = x ∨ y ∈ f := by
  unfold promote at hy
  have h1 := List.mem_of_mem_take hy
  simp only [List.mem_cons] at h1
  rcases h1 with rfl | h2
  · exact .inl rfl
  · exact .inr (List.mem_of_mem_erase h2)

theorem promote_nodup {cap x f} (hf : f.Nodup) : (promote cap x f).Nodup := by
  unfold promote
  apply List.Nodup.sublist (List.take_sublist cap _)
  rw [List.nodup_cons]
  exact ⟨hf.not_mem_erase, hf.erase x⟩

theorem promote_length_le (cap : Nat) (x : String) (f : List String) :
    (promote cap x f).length ≤ cap := by
  unfold promote
  exact List.length_take_le cap _

theorem mem_promote_head {cap x f} (hcap : 0 < cap) : x ∈ promote cap x f := by
  unfold promote
  cases cap with
  | zero => omega
  | succ k => simp

theorem focus_preserves_inv {cap budget costFn u s a t}
    (h : FocusHasType cap budget costFn u s a t) (inv : FocusInv cap s) :
    FocusInv cap t := by
  rcases inv with ⟨hsub, hnd, hlen⟩
  cases h with
  | @give p _ =>
    refine ⟨?_, promote_nodup hnd, promote_length_le cap p s.focus⟩
    intro y hy
    rcases mem_promote_subset hy with rfl | hmem
    · exact mem_add.mpr (.inl rfl)
    · exact mem_add.mpr (.inr (hsub y hmem))
  | offer _ =>
    exact ⟨hsub, hnd, hlen⟩
  | @recall p hp =>
    refine ⟨?_, promote_nodup hnd, promote_length_le cap p s.focus⟩
    intro y hy
    rcases mem_promote_subset hy with rfl | hmem
    · exact hp
    · exact hsub y hmem
  | @use r _ _ _ _ _ =>
    refine ⟨?_, promote_nodup hnd, promote_length_le cap r.conclusion s.focus⟩
    intro y hy
    rcases mem_promote_subset hy with rfl | hmem
    · exact mem_add.mpr (.inl rfl)
    · exact mem_add.mpr (.inr (hsub y hmem))

/-- Every well-typed focus step either preserves `store` (`recall`) or executes
    the erased action in `Dens.Kernel`. -/
theorem sound_kernel_step {cap budget costFn u s a t}
    (h : FocusHasType cap budget costFn u s a t) :
    run u s.store (eraseActs [a]) = some t.store := by
  cases h with
  | give hp =>
    simp only [eraseActs, run, Option.bind_eq_some]
    exact ⟨_, checked.mpr (.give hp), rfl⟩
  | offer ho =>
    simp only [eraseActs, run, Option.bind_eq_some]
    exact ⟨_, checked.mpr (.offer ho), rfl⟩
  | recall _ =>
    rfl
  | use hr ho ps mode _ =>
    simp only [eraseActs, run, Option.bind_eq_some]
    exact ⟨_, checked.mpr (.use hr ho ps mode), rfl⟩

/-- Soundness of arbitrary focus runs relative to the existing `Dens.Kernel`. -/
theorem sound_kernel_run {cap budget costFn u s xs t}
    (h : runFocus cap budget costFn u s xs = some t) :
    run u s.store (eraseActs xs) = some t.store := by
  induction xs generalizing s with
  | nil =>
    simp [runFocus] at h
    subst t
    rfl
  | cons a xs ih =>
    simp only [runFocus, Option.bind_eq_some] at h
    obtain ⟨mid, ha, hxs⟩ := h
    have hstep := sound_kernel_step (focusChecked.mp ha)
    have hrest := ih hxs
    have hcons : eraseActs (a :: xs) = eraseActs [a] ++ eraseActs xs := by
      cases a <;> rfl
    rw [hcons, run_append, hstep]
    exact hrest

theorem focus_run_inv {cap budget costFn u s xs t}
    (h : runFocus cap budget costFn u s xs = some t)
    (inv : FocusInv cap s) : FocusInv cap t := by
  induction xs generalizing s with
  | nil =>
    simp [runFocus] at h
    subst t
    exact inv
  | cons a xs ih =>
    simp only [runFocus, Option.bind_eq_some] at h
    obtain ⟨mid, ha, hxs⟩ := h
    exact ih hxs (focus_preserves_inv (focusChecked.mp ha) inv)

theorem focus_preserves_valid {cap budget costFn u s xs t}
    (h : runFocus cap budget costFn u s xs = some t)
    (v : Valid u s.store) (inv : FocusInv cap s) :
    Valid u t.store ∧ Extends s.store t.store ∧ FocusInv cap t :=
  let hk := invariant (sound_kernel_run h) v
  ⟨hk.1, hk.2, focus_run_inv h inv⟩

def FocusHonest {u} (m : Model u) : FocusAct → Prop
  | .give p => m.holds p
  | _ => True

theorem eraseActs_honest {u} {m : Model u} {xs : List FocusAct}
    (h : ∀ a ∈ xs, FocusHonest m a) :
    ∀ a ∈ eraseActs xs, Honest m a := by
  induction xs with
  | nil => intro a ha; cases ha
  | cons a xs ih =>
    have ha : FocusHonest m a := h a (by simp)
    have hxs : ∀ b ∈ xs, FocusHonest m b := fun b hb => h b (by simp [hb])
    cases a with
    | give p =>
      intro b hb
      simp only [eraseActs, List.mem_cons] at hb
      rcases hb with rfl | hb
      · exact ha
      · exact ih hxs b hb
    | offer id =>
      intro b hb
      simp only [eraseActs, List.mem_cons] at hb
      rcases hb with rfl | hb
      · trivial
      · exact ih hxs b hb
    | recall p =>
      exact ih hxs
    | use r =>
      intro b hb
      simp only [eraseActs, List.mem_cons] at hb
      rcases hb with rfl | hb
      · trivial
      · exact ih hxs b hb

/-- Truth soundness: regardless of focus capacity, retrieval budget, or any
    attachment-derived cost function, every derived persistent fact holds in
    any valid model `m : Model u`. -/
theorem focus_truth_sound {cap budget costFn u s xs t} {m : Model u}
    (h : runFocus cap budget costFn u s xs = some t)
    (v : TrueAt m s.store) (honest : ∀ a ∈ xs, FocusHonest m a) :
    TrueAt m t.store :=
  sound (sound_kernel_run h) v (eraseActs_honest honest)

/-! ### Zero-Cost Perfect Memory Recovers the Existing Kernel -/

def zeroCost : CostFn := fun _ => 0

theorem foldl_zero_cost (f : List String) (xs : List String) (acc : Nat) :
    xs.foldl (fun a p => if p ∈ f then a else a + 0) acc = acc := by
  induction xs generalizing acc with
  | nil => rfl
  | cons x xs ih =>
    simp only [List.foldl]
    by_cases hx : x ∈ f
    · simp only [hx, ↓reduceIte]; exact ih acc
    · simp only [hx, ↓reduceIte, Nat.add_zero]; exact ih acc

theorem retrievalCost_zero (f : List String) (r : Rule) :
    retrievalCost zeroCost f r = 0 :=
  foldl_zero_cost f (reqFacts r) 0

/-- Embed kernel actions into `FocusAct`. -/
def liftActs : List Act → List FocusAct
  | [] => []
  | .give p :: xs => .give p :: liftActs xs
  | .offer id :: xs => .offer id :: liftActs xs
  | .use r :: xs => .use r :: liftActs xs

theorem zeroCost_step_iff (cap budget : Nat) (u : Theory) (s : FocusState) (a : Act) :
    (stepFocus cap budget zeroCost u s (match a with
      | .give p => .give p | .offer id => .offer id | .use r => .use r)).map (·.store) =
    step u s.store a := by
  cases a <;> simp [stepFocus, step, retrievalCost_zero] <;> split <;> rfl

theorem zeroCost_run_iff (cap budget : Nat) (u : Theory) (s : FocusState) (xs : List Act) :
    (runFocus cap budget zeroCost u s (liftActs xs)).map (·.store) =
    run u s.store xs := by
  induction xs generalizing s with
  | nil => rfl
  | cons a xs ih =>
    cases a with
    | give p =>
      simp only [liftActs, runFocus, run, stepFocus, step]
      split <;> simp [ih]
    | offer id =>
      simp only [liftActs, runFocus, run, stepFocus, step]
      split <;> simp [ih]
    | use r =>
      simp only [liftActs, runFocus, run, stepFocus, step, retrievalCost_zero, Nat.zero_le,
        decide_true, Bool.and_true]
      split <;> simp [ih]

/-! ### Bounded Multi-Step Accessibility Under Focus and Retrieval Budget -/

/-- Declarative multi-step derivation judgment at a fixed `(given, offers, focus)`
    snapshot, bounding both proof height `n` and per-step retrieval cost `budget`.
    Unlike naive auto-firing, search evaluates against the fixed focus snapshot
    without evicting focus items mid-search. -/
inductive WithinFocus (costFn : CostFn) (budget : Nat) (u : Theory)
    (given offers focus : List String) : Nat → String → Prop where
  | base {n p} (h : p ∈ given) : WithinFocus costFn budget u given offers focus n p
  | derive {n r} (ok : u.admitRule r) (o : r.cert.id ∈ offers) (k : r.kind = .entails)
      (hc : retrievalCost costFn focus r ≤ budget)
      (ps : ∀ p ∈ r.premises, WithinFocus costFn budget u given offers focus n p) :
      WithinFocus costFn budget u given offers focus (n + 1) r.conclusion

/-- Every focus-accessible derivation is sound in `Bound.Within`. -/
theorem withinFocus_to_within {costFn budget u g o f n p}
    (h : WithinFocus costFn budget u g o f n p) : Within u g o n p := by
  induction h with
  | base hg => exact .base hg
  | derive ok ho k _ _ ih => exact .derive ok ho k ih

theorem withinFocus_sound {costFn budget u g o f n p} {m : Model u}
    (givens : ∀ x ∈ g, m.holds x)
    (h : WithinFocus costFn budget u g o f n p) : m.holds p :=
  boundedSound givens (withinFocus_to_within h)

theorem withinFocus_weaken_height {costFn budget u g o f n p}
    (h : WithinFocus costFn budget u g o f n p) :
    WithinFocus costFn budget u g o f (n + 1) p := by
  induction h with
  | base hg => exact .base hg
  | derive ok ho k hc _ ih => exact .derive ok ho k hc ih

end Dens
