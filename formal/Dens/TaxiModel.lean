import Dens.Examples

namespace Dens.Taxi
/- Two input files at one root. The set of possible shared pickup months
   is about the data. The separate constraint is about the path query.
   Names are abstract paths with equality after faithful formatting. -/
structure Situation where
  a : Month
  b : Month
  sharedPickup : Month → Prop
  allows : Month → Month → Prop
  fixedName : Month → Month → Month × String
  pubName : Month → Month → Month × Month

def holds (w : Situation) : String → Prop
  | "p_mix" => ∃ m, w.sharedPickup m
  | "p_fixed" => ∀ a b m, w.fixedName a m = w.fixedName b m
  | "c_free" => ∀ p q, w.allows p q
  | "c_same" => ∃ m, w.sharedPickup m ∧ w.allows m m ∧
      w.fixedName w.a m = w.fixedName w.b m
  | "p_two" => w.a ≠ w.b
  | "p_pub" => ∀ a p, (w.pubName a p).2 = a
  | "c_never" => ∀ p q, w.pubName w.a p ≠ w.pubName w.b q
  | _ => False

/-- Discharge the semantic entailment obligation for the entire taxi slice,
    even for situations where some of the premise facts are false. -/
def model (w : Situation) : Model u where
  holds := holds w
  sound := by
    intro r h _ inputs
    simp only [Theory.admitRule, Bool.and_eq_true, decide_eq_true_eq] at h
    have mem : r ∈ [R_same, R_never] := h.1.1.1.1
    simp only [List.mem_cons, List.not_mem_nil, or_false] at mem
    rcases mem with rfl | rfl
    · have fixed' : ∀ a b m, w.fixedName a m = w.fixedName b m :=
        inputs "p_fixed" (by decide)
      have free : ∀ p q, w.allows p q := inputs "c_free" (by decide)
      have mixed : ∃ m, w.sharedPickup m := inputs "p_mix" (by decide)
      obtain ⟨m, hm⟩ := mixed
      exact ⟨m, hm, free m m, fixed' _ _ _⟩
    · have pub : ∀ a p, (w.pubName a p).2 = a := inputs "p_pub" (by decide)
      have diff : w.a ≠ w.b := inputs "p_two" (by decide)
      intro p q eq
      exact diff ((pub w.a p).symm.trans ((congrArg Prod.snd eq).trans (pub w.b q)))

def exampleFiles : Situation := ⟨jan, feb, (· = jan), fun _ _ => True, fixed, published⟩

def prior : State := {facts := ["p_pub", "p_two", "p_fixed", "p_mix", "c_free"]}

theorem actualPrior : TrueAt (model exampleFiles) prior := by
  intro p hp
  simp [prior] at hp
  rcases hp with rfl | rfl | rfl | rfl | rfl
  · exact fun _ _ => rfl
  · exact twoInputs.1
  · exact fun _ _ _ => rfl
  · exact ⟨jan, rfl⟩
  · exact fun _ _ => trivial

theorem derived :
    let t := State.mk ("c_never" :: "c_same" :: prior.facts)
      ["R_never", "R_same"] [R_never, R_same]
    run u prior (present R_same ++ present R_never) = some t ∧
    TrueAt (model exampleFiles) t := by
  intro t
  have ok : run u prior (present R_same ++ present R_never) = some t := by decide
  exact ⟨ok, sound ok actualPrior (by simp [present, Honest])⟩
end Dens.Taxi
