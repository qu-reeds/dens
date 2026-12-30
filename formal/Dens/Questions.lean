import Dens.Examples

namespace Dens

/-- An observer may identify two witnesses. Examples include ignoring the
    annotation ID, or asking only which outcome now has some explanation. -/
def visible {α : Type} (key : Rule → α) (q : Query) (s : State) (k : α) :=
  ∃ r, access s q r ∧ key r = k

theorem visibleUse {α : Type} {u s t r} (ok : step u s (.use r) = some t)
    (key : Rule → α) (q : Query) (k : α) :
    visible key q t k ↔ visible key q s k ∨ (q r ∧ key r = k) := by
  cases checked.mp ok
  simp only [visible, access, mem_add]
  constructor
  · rintro ⟨x,⟨hx | hx,hq⟩,hk⟩
    · subst x; exact .inr ⟨hq,hk⟩
    · exact .inl ⟨x,⟨hx,hq⟩,hk⟩
  · rintro (⟨x,⟨hx,hq⟩,hk⟩ | ⟨hq,hk⟩)
    · exact ⟨x,⟨.inr hx,hq⟩,hk⟩
    · exact ⟨r,⟨.inl rfl,hq⟩,hk⟩

theorem redundant {α : Type} {u s t r} {key : Rule → α} {q : Query}
    (ok : step u s (.use r) = some t) (old : visible key q s (key r)) :
    visible key q t = visible key q s := by
  funext k
  rw [propext (visibleUse ok key q k)]
  apply propext
  exact ⟨fun h => h.elim id (fun e => e.2 ▸ old), Or.inl⟩

namespace Film

/-- Contrast with Film.richer on exactly the same use. -/
theorem sameAnsweredWhy :
    visible Rule.conclusion (why "c_pack") {available with used := [R_why2, R_why]} =
    visible Rule.conclusion (why "c_pack") {available with used := [R_why]} := by
  apply redundant (u := u) (r := R_why2) (by decide)
  exact ⟨R_why, ⟨by decide, by constructor <;> decide⟩, rfl⟩

/-- Knowing the footprint outcome does not supply the dependency on packing. -/
def priorFit : State := ⟨["c_fit","c_pack"], ["R_fit"], []⟩
theorem newConsequence :
    Enriched priorFit {priorFit with used := [R_fit]} (consequence "c_pack") :=
  (howTrue (u := u) (s := priorFit) (t := {priorFit with used := [R_fit]})
    (r := R_fit) (q := consequence "c_pack") (by decide) (by decide) (by decide)
    (by constructor <;> decide)).2

end Film
end Dens
