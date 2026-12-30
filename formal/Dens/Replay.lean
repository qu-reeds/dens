import Dens.Effects

namespace Dens

theorem extendsTrans {a b c} (h : Extends a b) (k : Extends b c) : Extends a c :=
  ⟨fun _ x => k.1 (h.1 x), fun _ x => k.2.1 (h.2.1 x), fun _ x => k.2.2 (h.2.2 x)⟩

theorem runGrows {u s xs t} (h : run u s xs = some t) : Extends s t := by
  induction xs generalizing s with
  | nil => simp [run] at h; subst t; simp [Extends]
  | cons a xs ih =>
    obtain ⟨_,ha,hx⟩ := Option.bind_eq_some.mp h
    exact extendsTrans (grows (checked.mp ha)) (ih hx)

theorem replayStep {u s a t v} (h : HasType u s a t) (e : Extends t v) :
    step u v a = some v := by
  have g := extendsTrans (grows h) e
  cases h with
  | @give p hp =>
    have mem : p ∈ v.facts := e.1 (mem_add.mpr (.inl rfl))
    simp [step, hp, add, mem]
  | @offer id ho =>
    have mem : id ∈ v.offers := e.2.1 (mem_add.mpr (.inl rfl))
    simp only [step, ho, if_true, add, mem]
  | @use r hr ho ps _ =>
    have hf : r.conclusion ∈ v.facts := e.1 (mem_add.mpr (.inl rfl))
    have hw : r ∈ v.used := e.2.2 (mem_add.mpr (.inl rfl))
    have av : ready u v r := by
      simp [ready, hr, g.2.1 ho, hf]
      exact fun x hx => g.1 (ps x hx)
    simp [step, av, add, hf, hw]

theorem replay {u s xs t v} (h : run u s xs = some t) (e : Extends t v) :
    run u v xs = some v := by
  induction xs generalizing s with
  | nil => rfl
  | cons a xs ih =>
    obtain ⟨_,ha,hx⟩ := Option.bind_eq_some.mp h
    have first := replayStep (checked.mp ha) (extendsTrans (runGrows hx) e)
    simp [run, first, ih hx]

/-- Thus the image of passage syntax is a left regular band with identity. -/
theorem leftRegular (u xs ys) : denote u (xs ++ ys ++ xs) = denote u (xs ++ ys) := by
  funext s t
  simp only [adequacy, run_append, Option.bind_eq_some]
  apply propext
  constructor
  · rintro ⟨_, ⟨m,h,k⟩,l⟩
    rw [replay h (runGrows k)] at l
    cases l
    exact ⟨m,h,k⟩
  · rintro ⟨m,h,k⟩
    exact ⟨t,⟨m,h,k⟩, replay h (runGrows k)⟩

theorem idempotent (u xs) : Rel.seq (denote u xs) (denote u xs) = denote u xs := by
  rw [← compose]
  simpa using leftRegular u xs []

end Dens
