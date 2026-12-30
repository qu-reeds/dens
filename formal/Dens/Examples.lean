import Dens.Domain
import Dens.Replay
import Dens.Slices

namespace Dens

def present (r : Rule) : List Act := [.offer r.cert.id, .use r]

namespace Film

theorem falseSo :
    run u {} ([.give "c_pack", .give "c_hop"] ++ present X_enable) = none := by decide

theorem corrected :
    run u {} ([.give "c_pack", .give "c_fit"] ++ present R_fit) =
      some ⟨["c_fit", "c_pack"], ["R_fit"], [R_fit]⟩ := by decide

def available : State := ⟨["c_load", "c_fit", "c_pack"], ["R_why", "R_why2"], []⟩

theorem differentReasons :
    step u available (.use R_why) = some {available with used := [R_why]} ∧
    step u available (.use R_why2) = some {available with used := [R_why2]} ∧
    R_why ≠ R_why2 ∧ R_why.conclusion = R_why2.conclusion := by decide

theorem richer :
    Enriched {available with used := [R_why]} {available with used := [R_why2, R_why]}
      (why "c_pack") :=
  (howTrue (u := u) (s := {available with used := [R_why]}) (r := R_why2)
    (t := {available with used := [R_why2, R_why]}) (q := why "c_pack")
    (by decide) (by decide) (by decide) (by constructor <;> decide)).2

theorem removeScope :
    step {u with assumptions := ["R_why"]} available (.use R_why2) = none := by decide

theorem removeEvidence :
    step {u with sources := ["ev_open", "ev_load"]} available (.use R_why) = none := by decide

/-- Equal facts do not suffice even for deciding whether the next use is legal. -/
theorem factsInsufficient :
    let s : State := {facts := ["c_word", "c_entry"]}
    let t := {s with offers := ["R_hop"]}
    s.facts = t.facts ∧ step u s (.use R_hop) = none ∧
    step u t (.use R_hop) = some {t with facts := "c_hop" :: t.facts, used := [R_hop]} := by
  decide
end Film

namespace Taxi
def x1 : State := {facts := ["c_same", "c_never", "p_fixed", "p_mix", "p_pub", "p_two"]}
def e12 : State := {x1 with facts := "c_free" :: x1.facts, offers := ["R_same"], used := [R_same]}

theorem laterExplanation :
    run u x1 ([.give "c_free"] ++ present R_same) = some e12 ∧
    run u x1 (present R_same ++ [.give "c_free"]) = none := by decide

theorem noncommutative :
    Rel.seq (denote u [.give "c_free"]) (denote u (present R_same)) ≠
    Rel.seq (denote u (present R_same)) (denote u [.give "c_free"]) := by
  rw [← compose, ← compose]
  intro h
  have ok := adequacy.mpr laterExplanation.1
  rw [h, adequacy, laterExplanation.2] at ok
  contradiction
end Taxi

/-- Two older observations now have a shared explanatory premise. This
    does not compose their histories into a third causal assertion. -/
def shared (s : State) (p a b : String) :=
  a ≠ b ∧ ∃ r ∈ s.used, ∃ t ∈ s.used,
    why a r ∧ why b t ∧ consequence p r ∧ consequence p t

namespace Skate
/-- Controlled split of e36, after its observations and before its links.
    The earlier evidential direction at e29 is retained. -/
def before : State :=
  ⟨["s_fast", "s_vent", "s_used", "s_many"], ["T_used"], [T_used]⟩
def after : State := {before with
  offers := ["T_site", "T_many", "T_half", "T_used"]
  used := [T_site, T_many, T_half, T_used]}

theorem fromEmpty :
    run u {} ([.give "s_many", .give "s_used"] ++ present T_used ++
      [.give "s_vent", .give "s_fast"]) = some before := by decide

theorem reveal :
    run u before (present T_half ++ present T_many ++ present T_site) = some after ∧
    before.facts = after.facts ∧
    ¬ shared before "s_fast" "s_used" "s_many" ∧
    shared after "s_fast" "s_used" "s_many" := by
  refine ⟨by decide, rfl, ?_, ?_⟩
  · simp [shared, before, why, Kind.explains, T_used]
  · refine ⟨by decide, T_site, by decide, T_many, by decide, ?_⟩
    simp [why, consequence, Kind.explains, T_site, T_many]

/-- Omit even the earlier evidential link. This is a controlled variant,
    not the observed narration. Four independent givens, then only links. -/
def isolated : State := {facts := before.facts}
def connected : State := {isolated with
  offers := ["T_site", "T_many", "T_half"]
  used := [T_site, T_many, T_half]}

theorem linksOnly :
    run u {} [.give "s_many", .give "s_used", .give "s_vent", .give "s_fast"] = some isolated ∧
    isolated.used = [] ∧ isolated.offers = [] ∧
    run u isolated (present T_half ++ present T_many ++ present T_site) = some connected ∧
    isolated.facts = connected.facts ∧
    access connected (why "s_fast") T_half ∧
    shared connected "s_fast" "s_used" "s_many" := by
  refine ⟨by decide, rfl, rfl, by decide, rfl, ?_, ?_⟩
  · exact ⟨by decide, by constructor <;> decide⟩
  · refine ⟨by decide, T_site, by decide, T_many, by decide, ?_⟩
    simp [why, consequence, Kind.explains, T_site, T_many]

theorem noDiagnosis :
    run u {} ([.give "s_many"] ++ present T_used) = none := by decide

theorem noPromotion : u.admitRule T_risk = false := by decide
end Skate

end Dens
