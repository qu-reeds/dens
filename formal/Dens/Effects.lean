import Dens.Access

namespace Dens

abbrev Rel (S : Type) := S → S → Prop

namespace Rel
variable {S : Type} {ι : Type}
def le (a b : Rel S) := ∀ s t, a s t → b s t
def one : Rel S := fun s t => s = t
def zero : Rel S := fun _ _ => False
def seq (a b : Rel S) : Rel S := fun s t => ∃ m, a s m ∧ b m t
def join (a b : Rel S) : Rel S := fun s t => a s t ∨ b s t
def sup (f : ι → Rel S) : Rel S := fun s t => ∃ i, f i s t
def deterministic (a : Rel S) := ∀ s t v, a s t → a s v → t = v

variable (a b c : Rel S) (f : ι → Rel S)
theorem refl : le a a := fun _ _ h => h
theorem trans (h : le a b) (k : le b c) : le a c := fun s t x => k s t (h s t x)
theorem antisymm (h : le a b) (k : le b a) : a = b :=
  funext fun s => funext fun t => propext ⟨h s t, k s t⟩
theorem least : le zero a := fun _ _ h => False.elim h
theorem lub : le (sup f) a ↔ ∀ i, le (f i) a := by
  constructor
  · exact fun h i s t x => h s t ⟨i,x⟩
  · rintro h s t ⟨i,x⟩
    exact h i s t x
theorem join_lub : le (join a b) c ↔ le a c ∧ le b c := by
  constructor
  · intro h
    exact ⟨fun s t x => h s t (.inl x), fun s t x => h s t (.inr x)⟩
  · exact fun h s t x => x.elim (h.1 s t) (h.2 s t)
theorem assoc : seq (seq a b) c = seq a (seq b c) := by
  funext s t
  apply propext
  constructor
  · rintro ⟨y, ⟨x,h,k⟩,l⟩
    exact ⟨x,h,y,k,l⟩
  · rintro ⟨x,h,y,k,l⟩
    exact ⟨y,⟨x,h,k⟩,l⟩
@[simp] theorem one_seq : seq one a = a := by funext s t; simp [seq, one]
@[simp] theorem seq_one : seq a one = a := by funext s t; simp [seq, one]
@[simp] theorem zero_seq : seq zero a = zero := by funext s t; simp [seq, zero]
@[simp] theorem seq_zero : seq a zero = zero := by funext s t; simp [seq, zero]
theorem sup_seq : seq (sup f) a = sup (fun i => seq (f i) a) := by
  funext s t
  apply propext
  constructor
  · rintro ⟨m,⟨i,h⟩,k⟩
    exact ⟨i,m,h,k⟩
  · rintro ⟨i,m,h,k⟩
    exact ⟨m,⟨i,h⟩,k⟩
theorem seq_sup : seq a (sup f) = sup (fun i => seq a (f i)) := by
  funext s t
  apply propext
  constructor
  · rintro ⟨m,h,i,k⟩
    exact ⟨i,m,h,k⟩
  · rintro ⟨i,m,h,k⟩
    exact ⟨m,h,i,k⟩
theorem join_seq : seq (join a b) c = join (seq a c) (seq b c) := by
  funext s t; simp [seq, join, or_and_right, exists_or]
theorem seq_join : seq a (join b c) = join (seq a b) (seq a c) := by
  funext s t; simp [seq, join, and_or_left, exists_or]
theorem join_assoc : join (join a b) c = join a (join b c) := by
  funext s t; simp [join, or_assoc]
theorem join_comm : join a b = join b a := by funext s t; simp [join, or_comm]
theorem join_idem : join a a = a := by funext s t; simp [join]

end Rel

/-- Independent relational semantics built from action typing and composition. -/
def denote (u : Theory) : List Act → Rel State
  | [] => Rel.one
  | a :: xs => Rel.seq (fun s => HasType u s a) (denote u xs)

theorem adequacy {u s xs t} : denote u xs s t ↔ run u s xs = some t := by
  induction xs generalizing s with
  | nil => simp [denote, Rel.one, run]
  | cons a xs ih => simp only [denote, Rel.seq, run, Option.bind_eq_some, checked, ih]

theorem compose (u xs ys) :
    denote u (xs ++ ys) = Rel.seq (denote u xs) (denote u ys) := by
  funext s t
  simp only [Rel.seq, adequacy, run_append, Option.bind_eq_some]

theorem functional (u xs) : Rel.deterministic (denote u xs) :=
  fun _ _ _ h k => Option.some.inj ((adequacy.mp h).symm.trans (adequacy.mp k))

/-- No single deterministic passage can even upper-bound these alternatives. -/
theorem noUpper {u xs s t} (h : run u s xs = some t) (ne : s ≠ t) :
    ¬ ∃ ys, Rel.le Rel.one (denote u ys) ∧ Rel.le (denote u xs) (denote u ys) := by
  rintro ⟨ys,i,j⟩
  exact ne (functional u ys s s t (i s s rfl) (j s t (adequacy.mpr h)))

/-- Joining compatible partial functions by graph union violates Gordon's
    definedness law. Pre-composition alternatives conflict, but post-composing
    each with the same disclosure makes their union deterministic. -/
theorem definedness {u p} (h : Theory.admitFact u p) :
    let a := denote u [.give p]
    ¬ Rel.deterministic (Rel.join Rel.one a) ∧
      Rel.deterministic (Rel.join (Rel.seq Rel.one a) (Rel.seq a a)) := by
  intro a
  have idem : Rel.seq a a = a := by
    unfold a
    rw [← compose]
    funext s t
    simp [adequacy, run, step, h, add]
    split <;> simp_all
  constructor
  · intro d
    have g : a {} {facts := [p]} := by
      simp [a, adequacy, run, step, h, add]
    have e := d {} {} _ (.inl rfl) (.inr g)
    cases e
  · rw [Rel.one_seq, idem, Rel.join_idem]
    exact functional _ _
end Dens
