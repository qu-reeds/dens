import Dens.Kernel

namespace Dens

/-- Recompute from the prefix's successful givens and offers. Never start
    a new budget at each unit with yesterday's derived facts as givens. -/
def layer (u : Theory) (given offers : List String) : Nat → State
  | 0 => ⟨given, offers, []⟩
  | n+1 =>
    let prev := layer u given offers n
    let usable := u.rules.filter (ready u prev)
    ⟨given ++ usable.map (·.conclusion), offers, usable⟩

/-- Independent declarative height bound. Only entailment can shorten the
    route to a fact. Other kinds require that fact as an extra leaf or subtree. -/
inductive Within (u : Theory) (given offers : List String) : Nat → String → Prop where
  | base {n p} (h : p ∈ given) : Within u given offers n p
  | derive {n r} (ok : u.admitRule r) (o : r.cert.id ∈ offers) (k : r.kind = .entails)
      (ps : ∀ p ∈ r.premises, Within u given offers n p) :
      Within u given offers (n+1) r.conclusion

variable {u : Theory} {g o : List String} {n : Nat} {p : String} {r : Rule}

theorem weaken (h : Within u g o n p) : Within u g o (n+1) p := by
  induction h with
  | base hg => exact .base hg
  | derive ok ho k _ ih => exact .derive ok ho k ih

theorem offered (u g o n) : (layer u g o n).offers = o := by cases n <;> rfl

theorem inLayer :
    r ∈ (layer u g o (n+1)).used ↔
      u.admitRule r ∧ r.cert.id ∈ o ∧
      (∀ p ∈ r.premises, p ∈ (layer u g o n).facts) ∧
      (r.kind = .entails ∨ r.conclusion ∈ (layer u g o n).facts) := by
  simp only [layer, List.mem_filter, ready, Bool.and_eq_true, decide_eq_true_eq,
    List.all_eq_true, Bool.or_eq_true, beq_iff_eq, offered]
  constructor
  · rintro ⟨_,⟨⟨a,b⟩,c⟩,d⟩
    exact ⟨a,b,c,d⟩
  · rintro ⟨a,b,c,d⟩
    have h := a
    simp only [Theory.admitRule, Bool.and_eq_true, decide_eq_true_eq] at h
    exact ⟨h.1.1.1.1,⟨⟨a,b⟩,c⟩,d⟩

theorem bounded :
    p ∈ (layer u g o n).facts ↔ Within u g o n p := by
  induction n generalizing p with
  | zero =>
    constructor
    · exact fun h => .base h
    · intro h; cases h with | base h => exact h
  | succ n ih =>
    have decomp : p ∈ (layer u g o (n+1)).facts ↔
        p ∈ g ∨ ∃ r ∈ (layer u g o (n+1)).used, r.conclusion = p := by
      simp only [layer, List.mem_append, List.mem_map]
    rw [decomp]
    constructor
    · rintro (h | ⟨r,hr,rfl⟩)
      · exact .base h
      obtain ⟨a,b,c,k | d⟩ := inLayer.mp hr
      · exact .derive a b k (fun x hx => ih.mp (c x hx))
      · exact weaken (ih.mp d)
    · intro h
      cases h with
      | base hg => exact .inl hg
      | derive a b k ps =>
        exact .inr ⟨_, inLayer.mpr ⟨a,b,fun x hx => ih.mpr (ps x hx), .inl k⟩, rfl⟩

theorem boundedWitness :
    r ∈ (layer u g o (n+1)).used ↔
      u.admitRule r ∧ r.cert.id ∈ o ∧
      (∀ p ∈ r.premises, Within u g o n p) ∧
      (r.kind = .entails ∨ Within u g o n r.conclusion) := by
  simp only [inLayer, bounded]

theorem boundedSound {m : Model u} (givens : ∀ x ∈ g, m.holds x)
    (h : Within u g o n p) : m.holds p := by
  induction h with
  | base hg => exact givens _ hg
  | derive ok _ k _ ih => exact m.sound _ ok k ih

theorem moreBudget (u g o n) : Extends (layer u g o n) (layer u g o (n+1)) := by
  refine ⟨fun _ h => bounded.mpr (weaken (bounded.mp h)), by simp [offered], ?_⟩
  cases n with
  | zero => simp [layer]
  | succ n =>
    intro r hr
    obtain ⟨a,b,c,d⟩ := boundedWitness.mp hr
    exact boundedWitness.mpr ⟨a,b, fun x hx => weaken (c x hx), d.imp_right weaken⟩

theorem layerValid (hg : ∀ x ∈ g, u.admitFact x = true) : Valid u (layer u g o n) := by
  constructor
  · intro x hx
    cases bounded.mp hx with
    | base h => exact hg _ h
    | derive ok _ _ _ =>
      simp only [Theory.admitRule, Bool.and_eq_true] at ok
      exact ok.2
  · cases n with
    | zero => simp [layer]
    | succ n =>
      intro r hr
      obtain ⟨a,b,c,k⟩ := boundedWitness.mp hr
      refine ⟨a, by rw [offered]; exact b, fun x hx => bounded.mpr (weaken (c x hx)), ?_⟩
      apply bounded.mpr
      rcases k with e | old
      · exact .derive a b e c
      · exact weaken old

end Dens
