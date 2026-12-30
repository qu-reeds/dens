import Dens.Kernel

namespace Dens

theorem run_append (u s xs ys) :
    run u s (xs ++ ys) = (run u s xs).bind (fun t => run u t ys) := by
  induction xs generalizing s with
  | nil => rfl
  | cons a xs ih => simp [run, ih, Option.bind_assoc]

theorem invariant {u s xs t} (h : run u s xs = some t)
    (v : Valid u s) : Valid u t ∧ Extends s t := by
  induction xs generalizing s with
  | nil =>
    simp [run] at h
    subst t
    exact ⟨v, by simp [Extends]⟩
  | cons a xs ih =>
    simp only [run, Option.bind_eq_some] at h
    obtain ⟨m, ha, ht⟩ := h
    have hm := checked.mp ha
    obtain ⟨v', f', o', w'⟩ := ih ht (preserves hm v)
    obtain ⟨f, o, w⟩ := grows hm
    exact ⟨v', fun _ h => f' (f h), fun _ h => o' (o h), fun _ h => w' (w h)⟩

theorem sound {u s xs t} {m : Model u} (h : run u s xs = some t)
    (v : TrueAt m s) (given : ∀ a ∈ xs, Honest m a) : TrueAt m t := by
  induction xs generalizing s with
  | nil => simp [run] at h; exact h ▸ v
  | cons a xs ih =>
    simp only [run, Option.bind_eq_some] at h
    obtain ⟨mid, ha, ht⟩ := h
    exact ih ht (soundStep (checked.mp ha) v (given a (by simp)))
      (fun b hb => given b (by simp [hb]))

/-- A query selects a family of *records*, not an integer. Reasons point
    into a claim. Consequences use it as one of possibly several premises. -/
abbrev Query := Rule → Prop

def why (p : String) : Query := fun r => r.kind.explains ∧ r.conclusion = p
def consequence (p : String) : Query := fun r => r.kind.explains ∧ p ∈ r.premises
def access (s : State) (q : Query) (r : Rule) := r ∈ s.used ∧ q r

def Enriched (s t : State) (q : Query) :=
  (∀ r, access s q r → access t q r) ∧ (∃ r, access t q r ∧ ¬ access s q r)

theorem monotone {s t q r} (h : Extends s t) (a : access s q r) : access t q r :=
  ⟨h.2.2 a.1, a.2⟩

/-- Strict gain for an already accepted conclusion with exact equality of
    *all* accepted facts. No proof irrelevance collapses the witness data. -/
theorem howTrue {u s r t q} (ok : step u s (.use r) = some t)
    (known : r.conclusion ∈ s.facts) (new : r ∉ s.used) (relevant : q r) :
    t.facts = s.facts ∧ Enriched s t q := by
  have ext := grows (checked.mp ok)
  refine ⟨?_, fun _ => monotone ext, r, ?_, fun h => new h.1⟩
  · cases checked.mp ok
    simp [add, known]
  · cases checked.mp ok
    exact ⟨mem_add.mpr (.inl rfl), relevant⟩

theorem noGain {u s a t q} (ok : step u s a = some t)
    (irrelevant : ∀ r, a = Act.use r → ¬ q r) :
    access t q = access s q := by
  funext r
  apply propext
  cases checked.mp ok with
  | give | offer => rfl
  | @use w _ _ _ _ =>
    simp only [access, mem_add]
    constructor
    · rintro ⟨rfl | h, hr⟩
      · exact False.elim (irrelevant _ rfl hr)
      · exact ⟨h, hr⟩
    · exact fun h => ⟨.inr h.1, h.2⟩

theorem repeatUse {u s r t} (ok : step u s (.use r) = some t) :
    step u t (.use r) = some t := by
  cases checked.mp ok with
  | use hr ho ps _ =>
    apply checked.mpr
    have he := @HasType.use u
      {s with facts := add r.conclusion s.facts, used := add r s.used}
      r hr ho (fun p hp => mem_add.mpr (.inr (ps p hp))) (.inr (mem_add.mpr (.inl rfl)))
    have hf : r.conclusion ∈ add r.conclusion s.facts := by simp
    have hw : r ∈ add r s.used := by simp
    have idem {α} [DecidableEq α] {x : α} {xs : List α} (hx : x ∈ xs) : add x xs = xs :=
      if_pos hx
    change HasType u _ _ {s with facts := add _ (add _ _), used := add _ (add _ _)} at he
    rw [idem hf, idem hw] at he
    exact he
end Dens
